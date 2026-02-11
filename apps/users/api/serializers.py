from rest_framework import serializers
from apps.users.models import User, Agent, TaxPayer, AdminProfile

class AdminProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = AdminProfile
        fields = ['full_name', 'phone', 'department']

class AgentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Agent
        fields = ['full_name', 'phone', 'active_status', 'station_location']
        read_only_fields = ['active_status']

class TaxPayerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxPayer
        fields = ['full_name', 'phone', 'address']

class UserProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = ['id', 'email', 'role']
        read_only_fields = ['email', 'role']