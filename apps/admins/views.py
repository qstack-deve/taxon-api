import random
from rest_framework import (
    viewsets, 
    status, 
    filters, 
    generics, 
    permissions
)
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from rest_framework import generics, filters
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import status
from rest_framework.views import APIView
from apps.users.models import  (
    TaxPayer,
    User,
    Agent
)
from utils.permissions import (
    IsAdmin, 
    IsActiveAgent
)
from apps.core.models import(
    Vehicle, 
    Payment,
    ManualExemption,
    DebtAdjustment,
    FineWaiver
)
from .serializers import (
    AdminVehicleDetailSerializer,
    AgentsSerializer,
    AdminVehicleSerializer,
    UserSerializer,
    PromoteAgentSerializer,
    ClearDebtSerializer,
    
)
from apps.admins.services.finance import FinanceDashboardService
from apps.admins.services.admin_dashboard import DashboardService

class ClearDebtView(APIView):
    """
    Allows an admin to clear a vehicle's debt for a specified period.
    This is for cases where a driver has a valid reason for not paying.
    """
    permission_classes = [IsAdmin]

    def post(self, request, vehicle_id):
        serializer = ClearDebtSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        vehicle = get_object_or_404(Vehicle, id=vehicle_id)
        admin_user = request.user

        try:
            with transaction.atomic():
                # 1. Create a ManualExemption to record the event
                exemption = ManualExemption.objects.create(
                    vehicle=vehicle,
                    admin=admin_user,
                    start_date=data['start_date'],
                    end_date=data['end_date'],
                    reason=data['reason']
                )

                # 2. Calculate the debt for the exempted period and create a DebtAdjustment
                days_exempted = (data['end_date'] - data['start_date']).days + 1
                debt_cleared = days_exempted * vehicle.daily_rate
                
                DebtAdjustment.objects.create(
                    vehicle=vehicle,
                    admin=admin_user,
                    amount=debt_cleared,
                    reason=f"Debt cleared for manual exemption: {exemption.id}"
                )

                # 3. If there's a fine, waive it
                if vehicle.fine > 0:
                    FineWaiver.objects.create(
                        vehicle=vehicle,
                        admin=admin_user,
                        waived_amount=vehicle.fine,
                        reason=f"Fine waived due to manual exemption: {exemption.id}"
                    )
                    vehicle.fine = 0
                    vehicle.save()

                # 4. Notify the user
                if vehicle.owner:
                    title = "Debt and Fine Clearance"
                    message = f"An administrator has cleared your debt and/or fine for the period {data['start_date']} to {data['end_date']} due to: {data['reason']}."
                    create_notification(
                        recipient=vehicle.owner.user,
                        title=title,
                        message=message,
                        notification_type='account_update'
                    )
                    # send_email(
                    #     to=[vehicle.owner.user.email],
                    #     subject=title,
                    #     html=f"<p>{message}</p>"
                    # )

            return Response({"message": "Debt cleared successfully."}, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AgentListView(generics.ListAPIView):
    """
    Lists all Agents in the system.
    """
    permission_classes = [IsAdmin]
    serializer_class = AgentsSerializer
    queryset = Agent.objects.select_related("user").all().order_by('-created_at')

class AgentDetailView(generics.RetrieveAPIView):
    """
    Retrieve details of a specific user by ID.
    """
    permission_classes = [IsAdmin]
    serializer_class = AgentsSerializer
    queryset = Agent.objects.select_related("user").all()

    lookup_field = 'id'

from apps.notifications.services import create_notification
from utils.emails import send_email


class ToggleAgentStatusView(APIView):
    def post(self, request, id):
        agent = get_object_or_404(Agent, id=id)
        if agent.active_status == 'active':
            agent.active_status = 'suspended'
            title = "Account Suspended"
            message = "Your agent account has been temporarily suspended by an administrator. Please contact support for more information."
        else:
            agent.active_status = 'active' 
            title = "Account Reactivated"
            message = "Your agent account has been reactivated. You can now continue your work."
        agent.save()

        # Send notification and email
        create_notification(
            recipient=agent.user,
            title=title,
            message=message,
            notification_type='account_update'
        )
        send_email(
            to=[agent.user.email],
            subject=title,
            html=f"<p>{message}</p>"
        )

        return Response({})


class PotentialAgentsListView(generics.ListAPIView):
    """
    Returns a list of users with role='taxpayer'.
    The admin sees this list to decide who to make an Agent.
    """
    permission_classes = [IsAdmin]
    serializer_class = UserSerializer
    
    def get_queryset(self):
        # Only show active users who are currently Taxpayers
        return User.objects.filter(role='taxpayer', is_active=True)

from django.db import transaction

class PromoteToAgentView(APIView):
    """
    Payload: { "user_id": "...", "station_location": "Main Market" }
    Action: Changes role to 'agent' and creates Agent profile.
    """
    permission_classes = [IsAdmin]

    def post(self, request):
        serializer = PromoteAgentSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user_id = serializer.validated_data['user_id']
        station = serializer.validated_data.get('station_location', '')

        user = get_object_or_404(User, id=user_id)

        # Check if already an agent
        if user.role == 'agent':
            return Response({"message": "User is already an Agent."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            with transaction.atomic():
                # 1. Update User Role
                user.role = 'agent'
                user.save()

                # 2. Determine Name (Fetch from TaxPayer profile if it exists)
                full_name = f"{user.first_name} {user.last_name}".strip() or user.email
                if hasattr(user, 'tax_payer_profile'):
                    full_name = user.tax_payer_profile.full_name

                # 3. Create Agent Profile
                # We use update_or_create just in case a profile was left over from before
                Agent.objects.update_or_create(
                    user=user,
                    defaults={
                        'full_name': full_name,
                        'station_location': station
                    }
                )

            # Send notification and email
            title = "Congratulations! You are now an Agent"
            message = "You have been promoted to an Agent. You can now log in to the agent portal to manage vehicles and payments."
            create_notification(
                recipient=user,
                title=title,
                message=message,
                notification_type='account_update'
            )
            send_email(
                to=[user.email],
                subject=title,
                html=f"<p>{message}</p>"
            )

            return Response({
                "message": f"Successfully promoted {full_name} to Agent.",
                "user_id": user.id,
                "new_role": user.role
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class VehicleViewSet(viewsets.ModelViewSet):
    queryset = Vehicle.objects.all().order_by('-created_at')
    serializer_class = AdminVehicleSerializer
    permission_classes = [IsAdmin]
    
    filter_backends = [filters.SearchFilter]
    search_fields = ['plate_number', 'phone_number']
    lookup_field = 'id'      
    
    def get_serializer_class(self):
        return AdminVehicleSerializer if self.action == 'list' else AdminVehicleDetailSerializer

    
    def perform_create(self, serializer):
        serializer.save(is_active=True, is_approved_by_admin=True)

    @action(detail=True, methods=['post'])
    def approve_vehicle(self, request, id=None):  
        vehicle = self.get_object()
        if vehicle.is_approved_by_admin:
            return Response(
                {"detail": "Vehicle is already approved."},
                status=status.HTTP_400_BAD_REQUEST
            )

        vehicle.is_approved_by_admin = True
        vehicle.is_active = True  
        vehicle.save()

        # Notify the user who created the vehicle
        if vehicle.created_by:
            title = "Vehicle Registration Approved"
            message = f"The registration for your vehicle with plate number {vehicle.plate_number} has been approved by an administrator."
            create_notification(
                recipient=vehicle.created_by,
                title=title,
                message=message,
                notification_type='new_sticker'
            )
            send_email(
                to=[vehicle.created_by.email],
                subject=title,
                html=f"<p>{message}</p>"
            )

        return Response(
            {"detail": "Vehicle has been approved successfully."},
            status=status.HTTP_200_OK
        )

class AdminDashboardView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        period = request.query_params.get('period', '30_days')
        vehicle_id = request.query_params.get('vehicle_id')
        agent_id = request.query_params.get('agent_id')
        
        data = DashboardService.get_dashboard_data(
            period=period,
            vehicle_id=vehicle_id,
            agent_id=agent_id
        )
        return Response(data)
    
class AdminFinanceDashboardView(APIView):
    permission_classes = [IsAdmin]

    def get(self, request):
        period = request.query_params.get('period', '30_days')
        vehicle_id = request.query_params.get('vehicle_id')
        agent_id = request.query_params.get('agent_id')
        
        data = FinanceDashboardService.get_dashboard_data(
            period=period,
            vehicle_id=vehicle_id,
            agent_id=agent_id
        )
        return Response(data)