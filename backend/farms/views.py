# enlever: from django.db.models import Q

from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import transaction

from .models import FarmProfile, FieldPlot, SensorReading, AnomalyEvent, AgentRecommendation
from .serializers import (
    FarmProfileSerializer, FieldPlotSerializer, SensorReadingSerializer,
    AnomalyEventSerializer, AgentRecommendationSerializer
)

class OwnerFilteredMixin:
    """Mixin: filtre un queryset selon l'utilisateur connecté.
    - si l'utilisateur est admin (user.is_admin()), renvoie le queryset complet.
    - sinon filtre selon `owner_lookup` (ex: 'owner' ou 'plot__farm__owner').
    """
    owner_lookup: str | None = None

    def filter_by_owner(self, queryset):
        user = self.request.user
        if getattr(user, "is_admin", lambda: False)():
            return queryset
        if not self.owner_lookup:
            return queryset
        return queryset.filter(**{self.owner_lookup: user})


class FarmProfileViewSet(OwnerFilteredMixin, viewsets.ModelViewSet):
    serializer_class = FarmProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    owner_lookup = 'owner'

    def get_queryset(self):
        # prefetch plots (many-to-one) for list/detail efficiency
        queryset = FarmProfile.objects.prefetch_related('plots')
        return self.filter_by_owner(queryset)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class FieldPlotViewSet(OwnerFilteredMixin, viewsets.ModelViewSet):
    serializer_class = FieldPlotSerializer
    permission_classes = [permissions.IsAuthenticated]
    owner_lookup = 'farm__owner'

    def get_queryset(self):
        farm_id = self.request.query_params.get('farm')
        # select_related to fetch farm and farm.owner in same query
        queryset = FieldPlot.objects.select_related('farm', 'farm__owner')
        queryset = self.filter_by_owner(queryset)

        if farm_id:
            queryset = queryset.filter(farm_id=farm_id)
        return queryset


class SensorReadingViewSet(OwnerFilteredMixin, viewsets.ModelViewSet):
    serializer_class = SensorReadingSerializer
    permission_classes = [permissions.IsAuthenticated]
    owner_lookup = 'plot__farm__owner'

    def get_queryset(self):
        plot_id = self.request.query_params.get('plot')
        sensor_type = self.request.query_params.get('sensor_type')

        queryset = SensorReading.objects.select_related('plot', 'plot__farm', 'plot__farm__owner')
        queryset = self.filter_by_owner(queryset)

        if plot_id:
            queryset = queryset.filter(plot_id=plot_id)
        if sensor_type:
            queryset = queryset.filter(sensor_type=sensor_type)

        # ordre par défaut : plus récent d'abord
        return queryset.order_by('-timestamp')

    @action(detail=False, methods=['post'])
    def bulk_create(self, request):
        """Create multiple SensorReading instances atomically."""
        # permission check (ex: seuls farmers et admins autorisés) — ajuster si nécessaire
        user = request.user
        if not (getattr(user, "is_admin", lambda: False)() or getattr(user, "is_farmer", lambda: False)()):
            return Response({'detail': 'Not allowed'}, status=status.HTTP_403_FORBIDDEN)

        serializer = self.get_serializer(data=request.data, many=True)
        serializer.is_valid(raise_exception=True)
        # make operation atomic to avoid partial inserts
        with transaction.atomic():
            # serializer.save() avec many=True renvoie la liste d'instances
            created = serializer.save()

        # retourner les représentations créées
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


class AnomalyEventViewSet(OwnerFilteredMixin, viewsets.ReadOnlyModelViewSet):
    serializer_class = AnomalyEventSerializer
    permission_classes = [permissions.IsAuthenticated]
    owner_lookup = 'plot__farm__owner'

    def get_queryset(self):
        plot_id = self.request.query_params.get('plot')
        severity = self.request.query_params.get('severity')

        queryset = AnomalyEvent.objects.select_related('plot', 'plot__farm')
        queryset = self.filter_by_owner(queryset)

        if plot_id:
            queryset = queryset.filter(plot_id=plot_id)
        if severity:
            queryset = queryset.filter(severity=severity)

        # ne renvoyer que les anomalies non résolues
        return queryset.filter(is_resolved=False)


class AgentRecommendationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AgentRecommendationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        # si admin: récupérer tout, avec la relation joinée pour éviter requêtes supplémentaires
        if getattr(user, "is_admin", lambda: False)():
            return AgentRecommendation.objects.select_related('anomaly_event', 'anomaly_event__plot', 'anomaly_event__plot__farm')
        # sinon filtrer par propriétaire de la ferme
        return AgentRecommendation.objects.filter(
            anomaly_event__plot__farm__owner=user
        ).select_related('anomaly_event', 'anomaly_event__plot')