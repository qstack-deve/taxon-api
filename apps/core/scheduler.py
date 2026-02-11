from apscheduler.schedulers.background import BackgroundScheduler
from django_apscheduler.jobstores import DjangoJobStore
from django.utils import timezone
from .models import VehicleExemption 

def check_exemption_statuses():
    """
    This job runs once a day to:
    1. Activate approved exemptions that start today.
    2. Expire active exemptions where the date has passed.
    """
    today = timezone.now().date()
    print(f"Running Exemption Check for {today}...")

    # --- PART 1: AUTO-DEACTIVATE ---
    # Find exemptions that are currently Active but their end_date is in the past
    to_deactivate = VehicleExemption.objects.filter(
        status='approved',
        end_date__lt=today,
        is_active=True
    )
    deactivated_count = to_deactivate.update(is_active=False)
    
    if deactivated_count > 0:
        print(f"Deactivated {deactivated_count} expired exemptions.")

    # --- PART 2: AUTO-ACTIVATE ---
    # Find exemptions that are Approved, Not Active yet, and Today is within range
    to_activate = VehicleExemption.objects.filter(
        status='approved',
        is_active=False,
        start_date__lte=today,
        end_date__gte=today
    )
    activated_count = to_activate.update(is_active=True)

    if activated_count > 0:
        print(f"Activated {activated_count} exemptions.")

def start():
    scheduler = BackgroundScheduler()
    # We add a job store in case you want to persist jobs, but standard memory is fine here
    
    # Schedule the job to run every day at 00:01 (1 minute past midnight)
    scheduler.add_job(check_exemption_statuses, 'cron', hour=0, minute=1)
    
    scheduler.start()