from rest_framework import permissions

class IsAgent(permissions.BasePermission):
    """
    Allows access only to users with the role 'AGENT' (or Admins).
    """
    def has_permission(self, request, view):
        # 1. User must be logged in
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 2. User must be an AGENT or an ADMIN (Superusers always get access)
        return request.user.role == 'agent' or request.user.is_superuser


class IsActiveAgent(permissions.BasePermission):
    """
    Allows access only to active agents, admins, or superusers.
    An agent is considered active if their `active_status` is not 'suspended'.
    """
    message = "Your agent account is suspended. Please contact an administrator."

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        # Admins and superusers always have access
        if request.user.role == 'admin' or request.user.is_superuser:
            return True

        # For agents, check their active status
        if request.user.role == 'agent':
            try:
                # Assuming the related name from User to Agent is 'agent_profile'
                agent_profile = request.user.agent_profile
                return agent_profile.active_status != 'suspended'
            except AttributeError:
                # This will be raised if the agent profile does not exist
                return False
        
        return False
    

class IsAdmin(permissions.BasePermission):
    """
    Allows access only to users with the role 'admin' (or Admins).
    """
    def has_permission(self, request, view):
        # 1. User must be logged in
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 2. User must be an AGENT or an ADMIN (Superusers always get access)
        return request.user.role == 'admin' or request.user.is_superuser
    
class IsAdminOrAgent(permissions.BasePermission):
    """
    Allows access only to users with the role 'admin' (or Admins).
    """
    def has_permission(self, request, view):
        # 1. User must be logged in
        if not request.user or not request.user.is_authenticated:
            return False
        
        # 2. User must be an AGENT or an ADMIN (Superusers always get access)
        return request.user.role == 'admin' or request.user.role == 'agent' or request.user.is_superuser

class IsTaxPayer(permissions.BasePermission):
    """
    Allows access only to users with the role 'taxpayer' (TaxPayers).
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.role == 'taxpayer'