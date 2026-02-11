from rest_framework import serializers
from django.utils import timezone
from apps.core.models import Payment, Vehicle, FineWaiver, DebtAdjustment, ManualExemption
from apps.users.models import (
    TaxPayer, User, Agent
)

class ClearDebtSerializer(serializers.Serializer):
    """
    Validates the payload for clearing a vehicle's debt.
    """
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    reason = serializers.CharField(max_length=500)

    def validate(self, data):
        if data['start_date'] > data['end_date']:
            raise serializers.ValidationError("End date must be after start date.")
        
        # Ensure the exemption period is in the past or today
        if data['end_date'] >= timezone.now().date():
            raise serializers.ValidationError("Debt clearance can only be applied to past dates.")
            
        return data

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'role', 'is_active']


class AgentsSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    class Meta:
        model = Agent
        fields = ['id', 'user', 'full_name', 'phone', 'station_location', 'active_status']

class TaxPayerSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaxPayer
        fields = ["full_name", "phone", "address", "created_at", "updated_at"]

class PromoteAgentSerializer(serializers.Serializer):
    """ Validate input for promoting a user """
    user_id = serializers.UUIDField()
    station_location = serializers.CharField(required=False, allow_blank=True)
    
class CreateVehicleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehicle
        fields = ['plate_number', 'owner_name', 'phone_number']


class PaymentSerializer(serializers.ModelSerializer):
    vehicle_plate = serializers.CharField(
        source="vehicle.plate_number",
        read_only=True
    )

    class Meta:
        model = Payment
        fields = [
            "id",
            'transaction_id',
            "vehicle",
            "vehicle_plate",
            "amount",
            "payment_method",
            'payment_status',
            "collected_by",
            "timestamp",
            "notes",
        ]
        read_only_fields = ["id", "timestamp"]


class AdminVehicleSerializer(serializers.ModelSerializer):
    current_balance = serializers.FloatField(read_only=True)
    total_paid = serializers.FloatField(read_only=True)
    total_expected_revenue = serializers.FloatField(read_only=True)
    compliance_status = serializers.ReadOnlyField()
    daily_rate = serializers.FloatField(read_only=True)
    exempted_days_count = serializers.ReadOnlyField() 

    recent_payments = serializers.SerializerMethodField()
    class Meta:
        model = Vehicle
        fields = [
            'id', 'plate_number', 'owner_name', 'phone_number', 
            'created_at', 'is_active', 'is_approved_by_admin', 'activated_at', 
            'current_balance', 'total_paid', 'total_expected_revenue',
            'daily_rate', 'compliance_status', 'exempted_days_count',
            'recent_payments'
        ]

    def get_recent_payments(self, obj):
        payments = obj.payments.order_by('-timestamp')[:3]
        return PaymentSerializer(payments, many=True).data




class VehicleFinanceSerializer(serializers.ModelSerializer):
    total_expected_revenue = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )
    total_paid = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )
    current_balance = serializers.DecimalField(
        max_digits=12, decimal_places=2, read_only=True
    )
    compliance_status = serializers.CharField(read_only=True)

    class Meta:
        model = Vehicle
        fields = [
            "id",
            "plate_number",
            "owner_name",
            "phone_number",
            "is_active",
            "is_approved_by_admin",
            "total_expected_revenue",
            "total_paid",
            "current_balance",
            "compliance_status",
        ]

class FineWaiverSerializer(serializers.ModelSerializer):
    class Meta:
        model = FineWaiver
        fields = '__all__'

class DebtAdjustmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = DebtAdjustment
        fields = '__all__'

class ManualExemptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ManualExemption
        fields = '__all__'


class AdminVehicleDetailSerializer(AdminVehicleSerializer):
    fine_waivers = FineWaiverSerializer(many=True, read_only=True)
    debt_adjustments = DebtAdjustmentSerializer(many=True, read_only=True)
    manual_exemptions = ManualExemptionSerializer(many=True, read_only=True)

    class Meta(AdminVehicleSerializer.Meta):
        fields = AdminVehicleSerializer.Meta.fields + [
            'fine_waivers', 
            'debt_adjustments', 
            'manual_exemptions'
        ]
