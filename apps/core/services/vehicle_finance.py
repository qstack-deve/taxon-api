from decimal import Decimal
from django.utils import timezone
from django.db.models import Sum

class VehicleFinanceService:
    """
    Service to handle complex financial calculations and compliance status for Vehicles.
    Extracted from the Vehicle model to improve testability and separation of concerns.
    """

    @staticmethod
    def calculate_days_since_activation(vehicle):
        """
        Calculates calendar days since vehicle became active.
        """
        if not vehicle.activated_at:
            return 0

        today = timezone.now().date()
        activation_date = vehicle.activated_at.date()

        delta = today - activation_date
        days_active = delta.days + 1  # include today

        # Logic: If activated late in the day (after 4 PM), don't count the first day?
        # Preserving original logic from model:
        activation_hour = timezone.localtime(vehicle.activated_at).hour
        if activation_hour >= 16:
            days_active -= 1

        return max(days_active, 0)

    @staticmethod
    def calculate_exemptions(vehicle):
        """
        Calculates how many days this vehicle was 'excused' from tax
        due to both regular and manual exemptions.
        """
        total_days = 0
        now_date = timezone.now().date()

        # 1. Regular, agent-requested exemptions
        approved_exemptions = vehicle.exemptions.filter(status='approved')
        for exemption in approved_exemptions:
            end = min(exemption.end_date, now_date)
            if end >= exemption.start_date:
                duration = (end - exemption.start_date).days + 1
                total_days += duration
        
        # 2. Manual, admin-created exemptions
        manual_exemptions = vehicle.manual_exemptions.all()
        for exemption in manual_exemptions:
            end = min(exemption.end_date, now_date)
            if end >= exemption.start_date:
                duration = (end - exemption.start_date).days + 1
                total_days += duration

        return total_days

    @staticmethod
    def calculate_expected_revenue(vehicle):
        """
        (Total Days - Excused Days) * Daily Rate
        """
        if not vehicle.is_active:
            return Decimal("0.00")
            
        days_active = VehicleFinanceService.calculate_days_since_activation(vehicle)
        exempted_days = VehicleFinanceService.calculate_exemptions(vehicle)
        
        chargeable_days = days_active - exempted_days
        
        # Safety check to prevent negative bills
        chargeable_days = max(chargeable_days, 0)
        
        return Decimal(chargeable_days) * vehicle.daily_rate

    @staticmethod
    def calculate_total_paid(vehicle):
        """
        Sum of all verified payments.
        """
        # Only count payments that were successfully completed
        result = vehicle.payments.filter(payment_status='success').aggregate(total=Sum('amount'))
        return result['total'] or Decimal("0.00")
        
    @staticmethod
    def calculate_total_credits(vehicle):
        """
        Sum of all verified payments and administrative debt adjustments.
        """
        total_payments = vehicle.payments.filter(payment_status='success').aggregate(total=Sum('amount'))['total'] or Decimal("0.00")
        total_adjustments = vehicle.debt_adjustments.aggregate(total=Sum('amount'))['total'] or Decimal("0.00")
        
        return total_payments + total_adjustments

    @staticmethod
    def calculate_current_balance(vehicle):
        """
        Total Financial Position = (Credits - Expected) - Fine
        This is the final number the user sees in their wallet.
        """
        total_credits = VehicleFinanceService.calculate_total_credits(vehicle)
        expected = VehicleFinanceService.calculate_expected_revenue(vehicle)
        
        # Ensure Decimals
        fine = vehicle.fine if vehicle.fine else Decimal("0.00")
        
        # Tax Balance is (Credits - Expected)
        tax_balance = Decimal(str(total_credits)) - Decimal(str(expected))
        
        # Total Balance is Tax Balance - Fine
        return tax_balance - fine

    @staticmethod
    def get_compliance_status(vehicle):
        """
        Returns the status based on the 7-day rule.
        CRITICAL: We must check debt against tax only, ignoring the fine.
        """
        # 1. Reconstruct the Tax-Only Balance (Back out the fine)
        current_bal = VehicleFinanceService.calculate_current_balance(vehicle)
        fine = vehicle.fine if vehicle.fine else Decimal("0.00")
        
        # This represents pure tax debt (e.g., -700 for 7 days)
        tax_only_balance = current_bal + fine 
        
        daily_rate = vehicle.daily_rate
        
        # If tax balance is positive or zero, they are good
        if tax_only_balance >= 0:
            return "compliant"
            
        # 2. Check debt depth logic
        # We want to trigger if they owe MORE than 6 days (i.e., 7 days or more).
        # Since debt is negative, we check if balance is LOWER than the negative limit.
        
        # Example: Rate 100. Limit is 6 days = -600.
        # If balance is -700, -700 < -600 is True (Trigger Inactive)
        debt_limit = -(Decimal(daily_rate) * 6)
        
        if tax_only_balance < debt_limit:
            # Trigger the fine if it hasn't been applied yet
            if vehicle.fine == 0:
                vehicle.fine = 2000
                vehicle.save()
            return "overdue"
        
        return "warning"