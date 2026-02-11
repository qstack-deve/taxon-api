from django.urls import path
from .payments.views import (
    InitializePaymentView, 
    VerifyPaymentView
)
from .payments.views import paystack_webhook
from .views import (
    ClaimProfileView, 
    RequestOTPView, 
    VerifyOTPView,
    TaxpayerVehicleView,
    TaxpayerVehicleHistoryView
    
)

urlpatterns = [
    path('payments/initialize/', InitializePaymentView.as_view(), name='init_payment'),

    path('payments/verify/', VerifyPaymentView.as_view(), name='verify_payment'),

    path('payments/callback/', VerifyPaymentView.as_view(), name='payment_callback'),
    
    path('my-vehicle/', TaxpayerVehicleView.as_view(), name='my-vehicle'),

    path('history/', TaxpayerVehicleHistoryView.as_view(), name='vehicle-history'),

    path('claim/request-otp/', RequestOTPView.as_view(), name='request-otp'),

    path('claim/verify-otp/', VerifyOTPView.as_view(), name='verify-otp'),

    path('claim/<str:plate_number>/', ClaimProfileView.as_view(), name='claim-profile'),
]

