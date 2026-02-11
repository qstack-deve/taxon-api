import pytest
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from apps.core.models import Vehicle
from apps.core.services.vehicle_finance import VehicleFinanceService
from apps.users.models.users import User

@pytest.mark.django_db
def test_vehicle_fine_logic():
    """
    Tests the fining logic in the VehicleFinanceService.
    """
    user = User.objects.create(email='test@example.com', role='admin')
    vehicle = Vehicle.objects.create(
        plate_number='TEST-123',
        owner_name='Test Owner',
        daily_rate=150,
        activated_at=timezone.now() - timedelta(days=10)
    )

    # Initially, no fine
    assert vehicle.fine == 0

    # Let's simulate a situation where the vehicle is owing for more than 7 days
    # Total expected revenue for 10 days is 1500
    # Let's say the user has paid nothing
    # The balance should be -1500

    # Check compliance status
    status = VehicleFinanceService.get_compliance_status(vehicle)

    # The status should be INACTIVE_DUE_TO_DEBT
    assert status == "INACTIVE_DUE_TO_DEBT"

    # The fine should be 2000
    vehicle.refresh_from_db()
    assert vehicle.fine == 2000

    # The balance should be -3500
    balance = VehicleFinanceService.calculate_current_balance(vehicle)
    assert balance == Decimal('-3500.00')

    # Now, let's say the user pays 3500
    vehicle.payments.create(amount=3500, payment_status='success')

    # The balance should be 0
    balance = VehicleFinanceService.calculate_current_balance(vehicle)
    assert balance == Decimal('0.00')

    # The compliance status should be ACTIVE
    status = VehicleFinanceService.get_compliance_status(vehicle)
    assert status == "ACTIVE"
