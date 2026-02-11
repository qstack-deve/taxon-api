from rest_framework import generics, permissions
from .serializers import (
    UserProfileSerializer,
    TaxPayerProfileSerializer,
    AgentProfileSerializer
)
from ..models import Agent, TaxPayer

class UserProfileView(generics.RetrieveUpdateAPIView):
    """
    Endpoint for users to view and update their own profile.
    Supports both Agents and TaxPayers.
    """
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user
    

class AgentProfileView(generics.RetrieveUpdateAPIView):
    """
    Endpoint for agents to view and update their own profile.
    """
    serializer_class = AgentProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        agent = Agent.objects.get(user=self.request.user)
        return agent
    

class TaxPayerProfileView(generics.RetrieveUpdateAPIView):
    """
    Endpoint for taxpayers to view and update their own profile.
    """
    serializer_class = TaxPayerProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        taxpayer = TaxPayer.objects.get(user=self.request.user)
        return taxpayer
    