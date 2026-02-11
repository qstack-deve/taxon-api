from django.urls import path
from .views import UserProfileView, AgentProfileView, TaxPayerProfileView

urlpatterns = [
    path('me/', UserProfileView.as_view(), name='user-profile'),
    path('agent/', AgentProfileView.as_view(), name='agent-profile'),
    path('taxpayer/', TaxPayerProfileView.as_view(), name='taxpayer-profile'),
]