import uuid
import secrets
import os
import requests
from django.conf import settings

# Read Paystack keys from environment
PAYSTACK_SECRET_KEY = os.getenv('PAYSTACK_SECRET_KEY', 'sk_test_xxxx')
PAYSTACK_PUBLIC_KEY = os.getenv('PAYSTACK_PUBLIC_KEY', 'pk_test_xxxx') 
# PAYSTACK_CALLBACK_URL = 'http://localhost:3000/payments/callback/' # development testing
PAYSTACK_CALLBACK_URL = os.getenv('PAYSTACK_CALLBACK_URL')


class PaystackGateway:
    """
    Service class to handle Paystack logic.
    Currently mocks responses so you can build the frontend.
    """
    
    @staticmethod
    def initialize_payment(email, amount, reference):
        """
        Step 1: Initialize the transaction
        Amount expected in Naira (function converts to Kobo for Paystack if needed)
        """
        url = 'https://api.paystack.co/transaction/initialize'
        headers = {'Authorization': f'Bearer {PAYSTACK_SECRET_KEY}'}
        data = {
            'email': email,
            'amount': int(amount * 100),  # Convert to kobo
            'reference': reference,
            'callback_url': PAYSTACK_CALLBACK_URL
            }
        
        try:
            response = requests.post(url, headers=headers, json=data)
            return response.json()
        except Exception as e:
            print(f"Error initializing Paystack payment: {str(e)}")
            return {
                "status": False,
                "message": f"Payment initialization failed: {str(e)}",
                "data": None
            }

    @staticmethod
    def verify_payment(reference):
        """
        Step 2: Verify the status of a transaction
        """
        url = f'https://api.paystack.co/transaction/verify/{reference}'
        headers = {'Authorization': f'Bearer {PAYSTACK_SECRET_KEY}'}
        
        try:
            response = requests.get(url, headers=headers)
            response_data = response.json()
            if response_data.get('status') and response_data.get('data', {}).get('status') == 'success':
                return True
            return False
        except Exception as e:
            print(f"Error verifying Paystack payment: {str(e)}")
            return False

    @staticmethod
    def verify_webhook_signature(payload, signature):
        """
        Verify that a webhook is genuinely from Paystack
        payload: request body as string
        signature: X-Paystack-Signature header value
        """
        import hmac
        import hashlib
        
        expected_signature = hmac.new(
            PAYSTACK_SECRET_KEY.encode(),
            payload,
            hashlib.sha512
        ).hexdigest()
        
        return signature == expected_signature