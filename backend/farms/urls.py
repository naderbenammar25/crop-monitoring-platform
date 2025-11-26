from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'farms', views.FarmProfileViewSet, basename='farm')
router.register(r'plots', views.FieldPlotViewSet, basename='plot')
router.register(r'sensor-readings', views.SensorReadingViewSet, basename='sensorreading')
router.register(r'anomalies', views.AnomalyEventViewSet, basename='anomalyevent')
router.register(r'recommendations', views.AgentRecommendationViewSet, basename='agentrecommendation')

urlpatterns = [
    path('api/', include(router.urls)),
]