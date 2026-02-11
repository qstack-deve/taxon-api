from rest_framework import serializers
from apps.admins.serializers import AdminVehicleSerializer
from apps.core.models import (
    Payment, Vehicle, VehicleExemption,
    ManualExemption, FineWaiver, DebtAdjustment
)
from rest_framework import serializers


class DriverPaymentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'amount', 'payment_method', 'driver', 'timestamp', 'notes']



class VehicleExemptionSerializer(serializers.ModelSerializer):
    reason_display = serializers.CharField(source='get_reason_display', read_only=True)

    class Meta:
        model = VehicleExemption
        fields = [
            'id', 'vehicle', 'start_date', 'end_date', 
            'reason', 'reason_display', 'description', 
            'is_approved', 'created_at'
        ]
        read_only_fields = ['is_approved', 'created_at']


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'transaction_id', 'amount', 'payment_method', 'payment_status', 'reference', 'timestamp', 'notes']


# --- 3. Taxpayer Vehicle Serializer (For the User App) ---
class TaxpayerVehicleSerializer(serializers.ModelSerializer):
    current_balance = serializers.FloatField(read_only=True)
    balance_without_fine = serializers.FloatField(read_only=True)
    compliance_status = serializers.ReadOnlyField() # The new 7-day rule status
    daily_rate = serializers.FloatField(read_only=True)
    unpaid_days = serializers.SerializerMethodField()

    recent_payments = serializers.SerializerMethodField()

    class Meta:
        model = Vehicle
        fields = [
            'id', 'plate_number', "owner", 'owner_name', 'phone_number', 'qr_code',
            'is_active', 'created_at', 'fine', 'balance_without_fine', 'unpaid_days',
            'current_balance', 'daily_rate',
            'compliance_status', 
            'recent_payments'
        ]

    def get_recent_payments(self, obj):
        payments = obj.payments.order_by('-timestamp')[:5] # Increased to 5 for better context
        return PaymentSerializer(payments, many=True).data

    def qr_code(self, obj):
        return obj.qr_code.url if obj.qr_code else None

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

class VehicleDetailSerializer(TaxpayerVehicleSerializer):
    fine_waivers = FineWaiverSerializer(many=True, read_only=True)
    debt_adjustments = DebtAdjustmentSerializer(many=True, read_only=True)
    manual_exemptions = ManualExemptionSerializer(many=True, read_only=True)

    class Meta(TaxpayerVehicleSerializer.Meta):
        fields = TaxpayerVehicleSerializer.Meta.fields + [
            'fine_waivers', 
            'debt_adjustments', 
            'manual_exemptions'
        ]

class VehicleHistorySerializer(serializers.ModelSerializer):
    # Nested Serializers for related history
    fine_waivers = FineWaiverSerializer(many=True, read_only=True)
    debt_adjustments = DebtAdjustmentSerializer(many=True, read_only=True)
    exemptions = VehicleExemptionSerializer(many=True, read_only=True)
    payments = PaymentSerializer(many=True, read_only=True)
    manual_exemptions = ManualExemptionSerializer(many=True, read_only=True)

    class Meta:
        model = Vehicle  # You must specify the model
        fields = [
            # 1. Identity Fields (The Vehicle itself)
            'id',
            # 2. The Historical Data (The nested relationships)
            'fine_waivers', 
            'debt_adjustments', 
            'exemptions',
            'payments',
            'manual_exemptions',
        ]
        # Optional: Depth allows you to see details inside the vehicle fields if needed, 
        # but usually 0 (default) is best when using specific nested serializers above.
        depth = 0

