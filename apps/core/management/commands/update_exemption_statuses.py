from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.core.models import VehicleExemption
from django.db.models import Q

class Command(BaseCommand):
    help = 'Updates the is_active field for approved exemptions based on the current date.'

    def handle(self, *args, **kwargs):
        today = timezone.now().date()

        # Exemptions that should be active
        to_activate = VehicleExemption.objects.filter(
            status='approved',
            start_date__lte=today,
            end_date__gte=today,
            is_active=False
        )
        
        # Exemptions that should be inactive (expired)
        to_deactivate = VehicleExemption.objects.filter(
            status='approved',
            end_date__lt=today,
            is_active=True
        )

        activate_count = to_activate.update(is_active=True)
        deactivate_count = to_deactivate.update(is_active=False)

        self.stdout.write(self.style.SUCCESS(f'Activated {activate_count} exemption(s).'))
        self.stdout.write(self.style.SUCCESS(f'Deactivated {deactivate_count} exemption(s).'))
        self.stdout.write(self.style.SUCCESS('Finished updating exemption statuses.'))