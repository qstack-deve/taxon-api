from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from unittest.mock import patch
from apps.users.models.users import User
from apps.users.models.profiles import AdminProfile
from apps.core.models import Vehicle, VehicleExemption

class ExemptionCreateViewTests(APITestCase):

    def setUp(self):
        self.agent_user = User.objects.create_user(email='agent@example.com', password='password123', role='agent')
        self.admin_user = User.objects.create_user(email='admin@example.com', password='password123', role='admin')
        AdminProfile.objects.create(user=self.admin_user, full_name='Admin User', phone='1234567890')
        self.client.force_authenticate(user=self.agent_user)
        self.vehicle = Vehicle.objects.create(plate_number='TEST-V1', owner_name='Test Owner', phone_number='123')


    @patch('apps.core.exemptions.views.send_email')
    @patch('apps.core.exemptions.views.create_notification')
    def test_create_exemption_sends_notifications(self, mock_create_notification, mock_send_email):
        """
        Ensure that creating an exemption by an agent sends notifications to admins.
        """
        url = reverse('exemption-create')
        data = {
            'vehicle': self.vehicle.id,
            'start_date': '2026-01-25',
            'end_date': '2026-01-27',
            'reason': 'sickness',
        }
        response = self.client.post(url, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(VehicleExemption.objects.count(), 1)

        # Check that notification and email functions were called
        self.assertTrue(mock_create_notification.called)
        self.assertTrue(mock_send_email.called)

        # Check the content of the calls
        mock_create_notification.assert_called_once()
        call_args = mock_create_notification.call_args
        self.assertEqual(call_args[1]['recipient'], self.admin_user)
        self.assertIn('New Exemption Request', call_args[1]['title'])

        mock_send_email.assert_called_once()
        email_call_args = mock_send_email.call_args
        self.assertEqual(email_call_args[1]['to'], ['admin@example.com'])
        self.assertIn('New Exemption Request', email_call_args[1]['subject'])
