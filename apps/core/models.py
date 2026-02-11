from django.db import models
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum
from decimal import Decimal
import uuid
import qrcode
from io import BytesIO
from django.core.files import File
from PIL import Image, ImageDraw

from django.db import models
from django.db.models import Sum, Q
from django.utils import timezone
from decimal import Decimal
import uuid
import datetime

class Vehicle(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    owner = models.ForeignKey("users.TaxPayer", on_delete=models.CASCADE, related_name="vehicles", null=True, blank=True)
    created_by = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="created_vehicles")
    plate_number = models.CharField(max_length=20, unique=True, db_index=True)
    owner_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15)
    
    daily_rate = models.DecimalField(max_digits=6, decimal_places=2, default=150.00)
    qr_code = models.ImageField(upload_to='qr_codes/', blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_approved_by_admin = models.BooleanField(default=False)
    fine = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    activated_at = models.DateTimeField(null=True, blank=True)


    def __str__(self):
        return f"{self.plate_number} - {self.owner_name}"

    def save(self, *args, **kwargs):
        self.plate_number = self.plate_number.upper().strip()

        # Detect activation moment
        if self.is_active and self.is_approved_by_admin and self.activated_at is None:
            self.activated_at = timezone.now()

        if not self.qr_code:
            qr_image = qrcode.make(self.plate_number).convert("RGB")

            canvas_size = 290
            canvas = Image.new("RGB", (canvas_size, canvas_size), "white")

            qr_width, qr_height = qr_image.size
            pos = (
                (canvas_size - qr_width) // 2,
                (canvas_size - qr_height) // 2,
            )

            canvas.paste(qr_image, pos)

            buffer = BytesIO()
            canvas.save(buffer, format="PNG")
            buffer.seek(0)

            file_name = f"qr_{self.plate_number}.png"
            self.qr_code.save(file_name, File(buffer), save=False)

        super().save(*args, **kwargs)


    @property
    def days_since_activation(self):
        """
        Calculates calendar days since vehicle became active.
        Delegated to VehicleFinanceService.
        """
        from apps.core.services.vehicle_finance import VehicleFinanceService
        return VehicleFinanceService.calculate_days_since_activation(self)

    @property
    def exempted_days_count(self):
        """
        Calculates how many days this vehicle was 'excused' from tax.
        Delegated to VehicleFinanceService.
        """
        from apps.core.services.vehicle_finance import VehicleFinanceService
        return VehicleFinanceService.calculate_exemptions(self)

    @property
    def total_expected_revenue(self):
        """
        (Total Days - Excused Days) * Daily Rate
        Delegated to VehicleFinanceService.
        """
        from apps.core.services.vehicle_finance import VehicleFinanceService
        return VehicleFinanceService.calculate_expected_revenue(self)

    @property
    def total_credits(self):
        """Sum of all payments and adjustments."""
        from apps.core.services.vehicle_finance import VehicleFinanceService
        return VehicleFinanceService.calculate_total_credits(self)

    @property
    def total_paid(self):
        """Sum of actual money paid."""
        from apps.core.services.vehicle_finance import VehicleFinanceService
        return VehicleFinanceService.calculate_total_paid(self)

    @property
    def current_balance(self):
        from apps.core.services.vehicle_finance import VehicleFinanceService
        return VehicleFinanceService.calculate_current_balance(self)

    @property
    def balance_without_fine(self):
        """
        Total Credits - Total Expected Revenue (excluding fines)
        """
        from apps.core.services.vehicle_finance import VehicleFinanceService
        total_credits = VehicleFinanceService.calculate_total_credits(self)
        expected = VehicleFinanceService.calculate_expected_revenue(self)
        return total_credits - expected
    
    @property
    def compliance_status(self):
        """
        Returns the status based on your 7-day rule.
        Delegated to VehicleFinanceService.
        """
        from apps.core.services.vehicle_finance import VehicleFinanceService
        return VehicleFinanceService.get_compliance_status(self)
    
    
class VehicleExemption(models.Model):
    REASON_CHOICES = [
        ('sickness', 'Medical Issue / Sickness'),
        ('mechanical', 'Major Mechanical Breakdown'),
        ('theft', 'Vehicle Stolen'),
        ('accident', 'Accident'),
        ('other', 'Other'),
    ]

    
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
    ]

    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name="exemptions")
    requested_by = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="requested_exemptions")
    approved_by = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_exemptions")

    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    description = models.TextField(blank=True) # e.g., "Leg broken, hospital report attached"
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def is_approved(self):
        return self.status == 'approved'

    @property
    def is_active_exemption(self):
        # Auto-expire pending exemptions if end_date has passed
        if self.status == 'pending' and self.end_date < timezone.now().date():
            self.status = 'expired'
            self.save(update_fields=['status'])
        return self.status == 'approved' and self.start_date <= timezone.now().date() <= self.end_date
    
    def __str__(self):
        return f"{self.vehicle.plate_number} - {self.reason} ({self.status}) {self.is_active_exemption}"

class FineWaiver(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    vehicle = models.ForeignKey("core.Vehicle", on_delete=models.CASCADE, related_name="fine_waivers")
    admin = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, related_name="fine_waivers")
    waived_amount = models.DecimalField(max_digits=10, decimal_places=2)
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Fine waiver for {self.vehicle.plate_number}: {self.waived_amount}"

class DebtAdjustment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    vehicle = models.ForeignKey("core.Vehicle", on_delete=models.CASCADE, related_name="debt_adjustments")
    admin = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, related_name="debt_adjustments")
    amount = models.DecimalField(max_digits=10, decimal_places=2) # Should be positive
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Debt adjustment for {self.vehicle.plate_number}: {self.amount}"


class ManualExemption(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    vehicle = models.ForeignKey("core.Vehicle", on_delete=models.CASCADE, related_name="manual_exemptions")
    admin = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, related_name="manual_exemptions")
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def days_exempted(self):
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days + 1
        return 0

    def __str__(self):
        return f"Manual exemption for {self.vehicle.plate_number} ({self.days_exempted} days)"

class Payment(models.Model):
    PAYMENT_METHODS = [
        ('agent', 'Agent Cash'),
        ('online', 'Online Payment'),
        ('bank', 'Bank Transfer'),
        ("ussd", "USSD Payment"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    vehicle = models.ForeignKey("core.Vehicle", related_name='payments', on_delete=models.CASCADE)
    driver = models.ForeignKey("users.User", on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=100, choices=PAYMENT_METHODS, default='agent')
    reference = models.CharField(max_length=100, blank=True, null=True)
    transaction_id = models.CharField(max_length=100, blank=True, null=True)

    collected_by = models.ForeignKey(
        "users.Agent", 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name="collected_payments"
    ) 
    payment_status = models.CharField(max_length=100, choices=[
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('failed', 'Failed'),
    ], default='pending'
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"₦{self.amount} - {self.vehicle.plate_number}"

    class Meta:
        ordering = ['-timestamp']
        verbose_name_plural = "Payments"

    def save(self, *args, **kwargs):
        if not self.transaction_id:
            self.transaction_id = f"TXN-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)