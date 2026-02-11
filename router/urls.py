from django.urls import path, include
from apps.users.api.auth import urls as auth_urls

# agent imports

from apps.drivers.payments.views import paystack_webhook

urlpatterns = [
    path('auth/', include(auth_urls)),
    path('profile/', include('apps.users.api.urls')),
    path('driver/', include('apps.drivers.urls')),
    path('admin/', include('apps.admins.urls')),
    path('agent/', include('apps.agents.urls')),


    path('public/', include('apps.core.public.urls')),
    path('notifications/', include('apps.notifications.urls')),

    # External Webhooks (Paystack, etc.)
    path('webhooks/paystack/', paystack_webhook, name='paystack_webhook'),



]
