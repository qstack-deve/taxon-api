from rest_framework import serializers
from apps.core.models import Payment, Vehicle, VehicleExemption
from apps.users.api.serializers import (
    AgentProfileSerializer, AdminProfileSerializer
)
from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.core.models import Vehicle, VehicleExemption
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


class UserSummarySerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    profile_id = serializers.SerializerMethodField()
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'email', 'full_name', 'role', 'profile_id']

    def get_full_name(self, obj):
        # Check profiles in order of likelyhood
        if hasattr(obj, 'agent_profile'): return obj.agent_profile.full_name
        if hasattr(obj, 'tax_payer_profile'): return obj.tax_payer_profile.full_name
        if hasattr(obj, 'admin_profile'): return obj.admin_profile.full_name
        return "Unknown"

    def get_role(self, obj):
        if hasattr(obj, 'agent_profile'): return "Agent"
        if hasattr(obj, 'admin_profile'): return "Admin"
        if hasattr(obj, 'tax_payer_profile'): return "TaxPayer"
        return "User"

    def get_profile_id(self, obj):
        if hasattr(obj, 'agent_profile'): return str(obj.agent_profile.id)
        if hasattr(obj, 'admin_profile'): return str(obj.admin_profile.id)
        if hasattr(obj, 'tax_payer_profile'): return str(obj.tax_payer_profile.id)
        return None

# --- Helper: Vehicle Summary ---
class VehicleSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = [
            'id', 
            'plate_number', 
            # 'model', 
            # 'color'
        ]


class VehicleExemptionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleExemption
        fields = ['vehicle', 'start_date', 'end_date', 'reason', 'description']
        
    def validate(self, data):
        """
        Custom validation:
        1. Ensure start_date is in the future.
        2. Ensure end_date is after start_date.
        3. Prevent creating a new exemption if one is already pending for the vehicle.
        """
        # Rule 1: Must be a future date
        if data['start_date'] < timezone.now().date() + timedelta(days=1):
            raise serializers.ValidationError({"start_date": "Exemption must start from tomorrow onwards."})

        # Rule 2: End date must be after start date
        if data['start_date'] > data['end_date']:
            raise serializers.ValidationError({"end_date": "End date must be after start date."})

        # Rule 3: No overlapping pending exemptions
        vehicle = data.get('vehicle')
        if vehicle:
            existing_exemptions = VehicleExemption.objects.filter(
                vehicle=vehicle,
                status__in=['pending']
            )

            if self.instance:
                existing_exemptions = existing_exemptions.exclude(pk=self.instance.pk)

            if existing_exemptions.exists():
                raise serializers.ValidationError({
                    "vehicle": "An exemption for this vehicle is already pending review."
                })

        return data

    def create(self, validated_data):
        # We assume the view will pass 'requested_by' via serializer context or perform_create
        request = self.context.get('request')
        if request and hasattr(request, 'user'):
            validated_data['requested_by'] = request.user
        return super().create(validated_data)

class VehicleExemptionListSerializer(serializers.ModelSerializer):
    vehicle_plate = serializers.CharField(source='vehicle.plate_number', read_only=True)
    reason_display = serializers.CharField(source='get_reason_display', read_only=True)
    requested_by_name = serializers.SerializerMethodField()

    class Meta:
        model = VehicleExemption
        fields = [
            'id', 
            'vehicle_plate', 
            'reason_display', 
            'start_date', 
            'end_date', 
            'status', 
            'requested_by_name',
            'created_at'
        ]

    def get_requested_by_name(self, obj):
        # Quick access to name without loading full serializer overhead
        if obj.requested_by:
            # Reusing the logic from UserSummarySerializer or accessing profile directly
            if hasattr(obj.requested_by, 'agent_profile'): return obj.requested_by.agent_profile.full_name
            if hasattr(obj.requested_by, 'tax_payer_profile'): return obj.requested_by.tax_payer_profile.full_name
        return "Unknown"


class VehicleExemptionDetailSerializer(serializers.ModelSerializer):
    # Use the nested serializers we created at the top
    vehicle = VehicleSummarySerializer(read_only=True)
    requested_by = UserSummarySerializer(read_only=True)
    approved_by = UserSummarySerializer(read_only=True)
    
    display = serializers.CharField(source='get_display', read_only=True)
    reason_display = serializers.CharField(source='get_reason_display', read_only=True)

    class Meta:
        model = VehicleExemption
        fields = [
            'id', 
            'vehicle', 
            'start_date', 
            'end_date', 
            'reason', 
            'reason_display', 
            'description', 
            'status', 
            'display',
            'requested_by', 
            'approved_by', 
            'created_at', 
            'updated_at' 
        ]

class VehicleExemptionActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = VehicleExemption
        fields = ['status'] # We only allow changing the status

    def validate_status(self, value):
        if value not in ['approved', 'rejected']:
            raise serializers.ValidationError("Status must be either 'approved' or 'rejected'.")
        return value

    def update(self, instance, validated_data):
        # Automatically set who approved/rejected it based on the request user
        request = self.context.get('request')
        instance.status = validated_data.get('status', instance.status)
        
        if request and hasattr(request, 'user'):
            instance.approved_by = request.user
        
        instance.save()
        return instance