from rest_framework import permissions

class IsFarmOwnerOrAdmin(permissions.BasePermission):
    """
    Permission personnalisée pour permettre uniquement aux propriétaires de ferme ou aux admins
    """
    
    def has_object_permission(self, request, view, obj):
        # Les admins ont tous les droits
        if request.user.is_admin():
            return True
        
        # Vérifier si l'utilisateur est propriétaire de la ferme
        if hasattr(obj, 'owner'):
            return obj.owner == request.user
        elif hasattr(obj, 'farm'):
            return obj.farm.owner == request.user
        elif hasattr(obj, 'plot'):
            return obj.plot.farm.owner == request.user
        
        return False

class IsAdminUser(permissions.BasePermission):
    """
    Permission réservée aux administrateurs
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_admin()