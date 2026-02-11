from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
import uuid


class TaxPayer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    user = models.OneToOneField("users.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="tax_payer_profile")
    
    full_name = models.CharField(max_length=100) 
    phone = models.CharField(max_length=20)     
    address = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.full_name} ({self.phone})"


# --- Agent (If you need specific agent details) ---
class Agent(models.Model):

    ACTIVE_STATUS_CHOICES = [

        ("active", "Active"),
        ("inactive", "Inactive"),
        ("suspended", "Suspended"),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    user = models.OneToOneField("users.User", on_delete=models.CASCADE, related_name="agent_profile")
    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=100)
    station_location = models.CharField(max_length=100, blank=True)
    active_status = models.CharField(max_length=100, choices=ACTIVE_STATUS_CHOICES, default="active")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return self.user.email
    

class AdminProfile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, unique=True)
    user = models.OneToOneField("users.User", on_delete=models.CASCADE, related_name="admin_profile")
    
    full_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.email}"