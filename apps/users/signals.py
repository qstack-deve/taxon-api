# users/signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.conf import settings
from .models import TaxPayer, AdminProfile, Agent

@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def handle_user_profiles(sender, instance, created, **kwargs):
    if created:
        # Create an empty TaxPayer profile for every new user by default
        if instance.role == 'taxpayer':
            TaxPayer.objects.get_or_create(
                user=instance,
                defaults={'full_name': f"{instance.first_name} {instance.last_name}".strip()}
            )

    # If a user is updated to be an admin, ensure they have an admin profile
    if instance.role == 'admin':
        AdminProfile.objects.get_or_create(user=instance)
    
