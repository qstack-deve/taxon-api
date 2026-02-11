from rest_framework import serializers
from apps.core.models import Payment, Vehicle, VehicleExemption

class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'amount', 'payment_method', 'timestamp', 'notes']


class PublicVehicleSerializer(serializers.ModelSerializer):
    compliance_status = serializers.ReadOnlyField()

    class Meta:
        model = Vehicle
        fields = [
            'id', 'plate_number', 'current_balance', 'owner_name', 'phone_number', 
            'created_at', 'is_active', 'is_approved_by_admin', 'activated_at', 
            'daily_rate', 'compliance_status'
        ]

    