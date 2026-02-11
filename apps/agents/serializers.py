from rest_framework import serializers
from apps.core.models import Payment, Vehicle, VehicleExemption
from apps.users.models import TaxPayer
from django.utils import timezone
from django.db.models import Q

class AgentVehicleExemptionSerializer(serializers.ModelSerializer):
    reason_display = serializers.CharField(source='get_reason_display', read_only=True)
    class Meta:
        model = VehicleExemption
        fields = [
            'id',
            'vehicle',
            'reason',
            'reason_display',
            'start_date',
            'end_date',
            'is_active_exemption',
            'status', # This will show if it's PENDING or APPROVED
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class AgentVehicleSerializer(serializers.ModelSerializer):
    current_balance = serializers.FloatField(read_only=True)
    compliance_status = serializers.ReadOnlyField()
    unpaid_days = serializers.SerializerMethodField()
    recent_payments = serializers.SerializerMethodField()
    
    # We use 'current_exemption' to show the one relevant record (Active OR Pending)
    current_exemption = serializers.SerializerMethodField()
    
    class Meta:
        model = Vehicle
        fields = [  
            'id', 'plate_number', 'daily_rate', 'owner_name', 'phone_number', 
            'created_at', 'activated_at', 'fine',
            'current_balance', 'balance_without_fine', 'compliance_status', 
            'unpaid_days', 'current_exemption', 'recent_payments'
        ]

    def get_unpaid_days(self, obj):
        if obj.daily_rate > 0:
            # 1. Get the total financial balance (e.g., -2700)
            balance = obj.current_balance 
            
            # 2. Remove the fine to get just the tax debt (e.g., -2700 + 2000 = -700)
            fine = obj.fine if obj.fine else 0
            tax_only_balance = balance + fine
            
            # 3. Only calculate days if they are actually in debt
            if tax_only_balance < 0:
                # abs(-700) / 100 = 7 days
                return int(abs(tax_only_balance) / obj.daily_rate)
                
        return 0

    def get_recent_payments(self, obj):
        payments = obj.payments.order_by('-timestamp')[:3]
        return PaymentSerializer(payments, many=True).data

    def get_current_exemption(self, obj):
        # Show an exemption if the status is 'pending' or 'approved'
        # and the end_date hasn't passed yet. This allows users and agents
        # to see upcoming exemptions even before the start_date is reached.
        today = timezone.now().date()
        exemption = VehicleExemption.objects.filter(
            vehicle=obj,
            end_date__gte=today
        ).filter(
            Q(status='pending') | Q(status='approved')
        ).order_by('-created_at').first()

        if exemption:
            return AgentVehicleExemptionSerializer(exemption).data

        return None

class RecentActivitySerializer(serializers.Serializer):
    type = serializers.CharField()
    details = serializers.CharField()
    timestamp = serializers.DateTimeField()

class AgentDashboardSerializer(serializers.Serializer):
    vehicles_assessed = serializers.IntegerField()
    total_collected = serializers.DecimalField(max_digits=10, decimal_places=2)
    exemptions_created = serializers.IntegerField()
    average_collected = serializers.DecimalField(max_digits=10, decimal_places=2)
    recent_activities = RecentActivitySerializer(many=True)

    
class ReportExemptionSerializer(serializers.Serializer):
    """
    Serializer for agents to report a vehicle that is exempted but found on the road.
    """
    vehicle_id = serializers.IntegerField()
    reason = serializers.CharField()

    def validate_vehicle_id(self, value):
        """
        Check that the vehicle exists and is currently exempted.
        """
        today = timezone.now().date()
        try:
            vehicle = Vehicle.objects.get(id=value)
        except Vehicle.DoesNotExist:
            raise serializers.ValidationError("Vehicle not found.")

        exemption = vehicle.exemptions.filter(
            status='approved', 
            start_date__lte=today, 
            end_date__gte=today
        ).first()

        if not exemption:
            raise serializers.ValidationError("Vehicle is not currently exempted.")
        
        return value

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

