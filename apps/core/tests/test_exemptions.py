import pytest
from django.utils import timezone
from datetime import timedelta
from apps.core.models import Vehicle, VehicleExemption
from apps.users.models.users import User

@pytest.mark.django_db
def test_vehicle_exemption_is_active_property():
    """
    Tests the is_active_exemption property of the VehicleExemption model.
    """
    user = User.objects.create(email='test@example.com', role='admin')
    vehicle = Vehicle.objects.create(plate_number='TEST-123', owner_name='Test Owner')

    # 1. Exemption approved and within date range -> should be active
    exemption1 = VehicleExemption.objects.create(
        vehicle=vehicle,
        requested_by=user,
        status='approved',
        start_date=timezone.now().date() - timedelta(days=1),
        end_date=timezone.now().date() + timedelta(days=1)
    )
    assert exemption1.is_active_exemption is True

    # 2. Exemption approved but not yet started -> should be inactive
    exemption2 = VehicleExemption.objects.create(
        vehicle=vehicle,
        requested_by=user,
        status='approved',
        start_date=timezone.now().date() + timedelta(days=1),
        end_date=timezone.now().date() + timedelta(days=2)
    )
    assert exemption2.is_active_exemption is False

    # 3. Exemption approved but already expired -> should be inactive
    exemption3 = VehicleExemption.objects.create(
        vehicle=vehicle,
        requested_by=user,
        status='approved',
        start_date=timezone.now().date() - timedelta(days=2),
        end_date=timezone.now().date() - timedelta(days=1)
    )
    assert exemption3.is_active_exemption is False

    # 4. Exemption is pending -> should be inactive
    exemption4 = VehicleExemption.objects.create(
        vehicle=vehicle,
        requested_by=user,
        status='pending',
        start_date=timezone.now().date() - timedelta(days=1),
        end_date=timezone.now().date() + timedelta(days=1)
    )
    assert exemption4.is_active_exemption is False
