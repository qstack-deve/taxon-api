from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from unittest.mock import patch
from apps.users.models.users import User
from apps.users.models.profiles import AdminProfile, Agent
from apps.core.models import Vehicle, VehicleExemption
from django.utils import timezone
from datetime import timedelta
from apps.agents.serializers import AgentVehicleSerializer

class AgentVehicleViewSetTests(APITestCase):

    def setUp(self):
        self.agent_user = User.objects.create_user(email='agent@example.com', password='password123', role='agent')
        self.admin_user = User.objects.create_user(email='admin@example.com', password='password123', role='admin')
        AdminProfile.objects.create(user=self.admin_user, full_name='Admin User', phone='1234567890')
        self.client.force_authenticate(user=self.agent_user)

    @patch('apps.agents.views.send_email')
    @patch('apps.agents.views.create_notification')
    def test_create_vehicle_sends_notifications(self, mock_create_notification, mock_send_email):
        """
        Ensure that creating a vehicle by an agent sends notifications to admins.
        """
        url = reverse('agent-vehicles-list')
        data = {
            'plate_number': 'TEST-123',
            'owner_name': 'Test Owner',
            'phone_number': '1234567890',
        }
        response = self.client.post(url, data)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Vehicle.objects.count(), 1)

        # Check that notification and email functions were called
        self.assertTrue(mock_create_notification.called)
        self.assertTrue(mock_send_email.called)

        # Check the content of the calls
        mock_create_notification.assert_called_once()
        call_args = mock_create_notification.call_args
        self.assertEqual(call_args[1]['recipient'], self.admin_user)
        self.assertIn('New Vehicle Pending Approval', call_args[1]['title'])

        mock_send_email.assert_called_once()
        email_call_args = mock_send_email.call_args
        self.assertEqual(email_call_args[1]['to'], ['admin@example.com'])
        self.assertIn('New Vehicle Pending Approval', email_call_args[1]['subject'])

    @patch.object(Vehicle, 'current_balance', new_callable=property)
    def test_unpaid_days_calculation(self, mock_current_balance):
        """
        Ensure the 'unpaid_days' field is calculated correctly.
        """
        vehicle = Vehicle.objects.create(
            plate_number='TEST-PAY',
            owner_name='Test Owner',
            phone_number='1234567890',
            daily_rate=150.00,
            is_active=True,
            is_approved_by_admin=True
        )
        # Mock the current_balance to be a debt of 3 days
        mock_current_balance.return_value = -450.00

        url = reverse('agent-vehicles-detail', kwargs={'plate_number': vehicle.plate_number})
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['unpaid_days'], 3)

class AgentExemptionReportTests(APITestCase):
    def setUp(self):
        self.agent_user = User.objects.create_user(email='agent@example.com', password='password123', role='agent')
        self.admin_user = User.objects.create_user(email='admin@example.com', password='password123', role='admin')
        self.tax_payer_user = User.objects.create_user(email='owner@example.com', password='password123', role='taxpayer')
        
        Agent.objects.create(user=self.agent_user, full_name='Agent Smith')
        AdminProfile.objects.create(user=self.admin_user, full_name='Admin User')

        self.vehicle = Vehicle.objects.create(
            plate_number='EXEMPT-1',
            owner_name='Test Owner',
            phone_number='1234567890',
            owner=self.tax_payer_user,
            is_active=True,
            is_approved_by_admin=True
        )
        
        today = timezone.now().date()
        self.exemption = VehicleExemption.objects.create(
            vehicle=self.vehicle,
            reason='sickness',
            start_date=today,
            end_date=today + timedelta(days=5),
            status='approved',
            requested_by=self.tax_payer_user,
            approved_by=self.admin_user
        )
        self.client.force_authenticate(user=self.agent_user)

    @patch('apps.agents.views.send_email')
    @patch('apps.agents.views.create_notification')
    def test_report_exempted_vehicle(self, mock_create_notification, mock_send_email):
        url = reverse('exemption-report')
        data = {
            'vehicle_id': self.vehicle.id,
            'reason': 'Vehicle was seen operating commercially.'
        }
        
        response = self.client.post(url, data)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['detail'], 'Report submitted successfully.')
        
        self.assertTrue(mock_create_notification.called)
        self.assertTrue(mock_send_email.called)
        
        call_args = mock_create_notification.call_args
        self.assertEqual(call_args[1]['recipient'], self.admin_user)
        self.assertIn('Exempted Vehicle Reported', call_args[1]['title'])

class AgentVehicleSerializerTests(APITestCase):

    def setUp(self):
        self.agent_user = User.objects.create_user(email='agent@example.com', password='password123', role='agent')
        self.vehicle = Vehicle.objects.create(plate_number='TEST-SERIALIZER', owner_name='Test Owner', phone_number='1234567890')
        self.today = timezone.now().date()

    def test_get_active_exemption_with_pending_exemption(self):
        VehicleExemption.objects.create(vehicle=self.vehicle, status='pending', start_date=self.today, end_date=self.today + timedelta(days=2))
        serializer = AgentVehicleSerializer(instance=self.vehicle)
        self.assertEqual(serializer.data['active_exemption']['status'], 'pending')

    def test_get_active_exemption_with_approved_exemption(self):
        VehicleExemption.objects.create(vehicle=self.vehicle, status='approved', start_date=self.today, end_date=self.today + timedelta(days=2))
        serializer = AgentVehicleSerializer(instance=self.vehicle)
        self.assertEqual(serializer.data['active_exemption']['status'], 'approved')
        self.assertTrue(serializer.data['active_exemption']['is_exempt'])

    def test_get_active_exemption_with_rejected_exemption(self):
        VehicleExemption.objects.create(vehicle=self.vehicle, status='rejected', start_date=self.today, end_date=self.today + timedelta(days=2))
        serializer = AgentVehicleSerializer(instance=self.vehicle)
        self.assertEqual(serializer.data['active_exemption']['status'], 'rejected')

    def test_get_active_exemption_with_no_exemption(self):
        serializer = AgentVehicleSerializer(instance=self.vehicle)
        self.assertIsNone(serializer.data['active_exemption'])
        self.assertIsNone(serializer.data['active_exemption_status'])
