import random
from decimal import Decimal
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
from rest_framework.views import APIView
from rest_framework import status
from apps.users.models import  (
    TaxPayer,
    User,
    Agent
)
from apps.users.api import (
    UserProfileSerializer
)
from utils.permissions import (
    IsAdmin, 
    
)
from apps.core.models import(
    Vehicle, 
    Payment,
    VehicleExemption
)
from .serializers import (
    AgentVehicleSerializer,
    ReportExemptionSerializer,
    AgentDashboardSerializer
)

from utils.permissions import (
    IsActiveAgent
)
from apps.notifications.services import create_notification
from utils.emails import send_email

from apps.agents.services.agent_dashboard_service import get_agent_dashboard_data

class AgentDashboardView(generics.GenericAPIView):
    permission_classes = [IsActiveAgent]
    serializer_class = AgentDashboardSerializer

    def get(self, request):
        period = request.query_params.get('period', 'today')
        agent = request.user
        
        data = get_agent_dashboard_data(
            agent=agent,
            period=period
        )
        
        serializer = self.get_serializer(data)
        return Response(serializer.data)

class AgentVehicleViewSet(viewsets.ModelViewSet):
    queryset = Vehicle.objects.all().order_by('-created_at')
    serializer_class = AgentVehicleSerializer
    permission_classes = [IsActiveAgent]
    filter_backends = [filters.SearchFilter]
    search_fields = ['plate_number', 'phone_number']
    lookup_field = 'plate_number' 

    def retrieve(self, request, *args, **kwargs):
        vehicle = get_object_or_404(
            Vehicle,
            plate_number__iexact=kwargs[self.lookup_field]
        )

        if not vehicle.is_active:
            return Response(
                {
                    "detail": "This vehicle is currently inactive.",
                    "code": "VEHICLE_INACTIVE"
                },
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = self.get_serializer(vehicle)
        return Response(serializer.data)

    def perform_create(self, serializer):
        if self.request.user.role == 'agent':
            vehicle = serializer.save(is_active=False, is_approved_by_admin=False, created_by=self.request.user)
            
            # Send notification to admins
            admins = User.get_admins()
            admin_emails = User.get_admin_emails()
            
            title = f"New Vehicle Pending Approval"
            message = f"Agent {self.request.user.email} has registered a new vehicle ({vehicle.plate_number}). Please review and approve it."
            
            for admin in admins:
                create_notification(
                    recipient=admin,
                    title=title,
                    message=message,
                    notification_type='new_sticker'
                )
            
            if admin_emails:
                send_email(
                    to=list(admin_emails),
                    subject=title,
                    html=f"<p>{message}</p>"
                )
        else:
            serializer.save(is_active=True, is_approved_by_admin=True, created_by=self.request.user)

    # agent can only pay the vehicle dues
    @action(detail=True, methods=['post'])
    def pay(self, request, plate_number=None):

        vehicle = self.get_object()

        agent = Agent.objects.get(user=request.user)
        amount_raw = request.data.get('amount')
        
        if not amount_raw:
            return Response({"error": "Amount is required"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            amount = Decimal(str(amount_raw))
        except (ValueError, TypeError):
            return Response({"error": "Invalid amount format"}, status=status.HTTP_400_BAD_REQUEST)

        payment = Payment.objects.create(
            vehicle=vehicle,
            amount=amount,
            payment_method='agent',
            collected_by=agent,
            payment_status='success',
            notes=f"Collected manually via Agent App"
        )

        # Notify vehicle owner
        if vehicle.owner and vehicle.owner.user:
            title = "Payment Received"
            message = f"A payment of ₦{amount} has been received for your vehicle with plate number {vehicle.plate_number}."
            create_notification(
                recipient=vehicle.owner.user,
                title=title,
                message=message,
                notification_type='payment_received'
            )
            send_email(
                to=[vehicle.owner.user.email],
                subject=title,
                html=f"<p>{message}</p>"
            )

        # Return updated vehicle data (so the frontend updates the balance instantly)
        serializer = self.get_serializer(vehicle)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'], serializer_class=ReportExemptionSerializer)
    def report_exemption(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        vehicle = Vehicle.objects.get(id=serializer.validated_data['vehicle_id'])
        reason = serializer.validated_data['reason']
        agent = request.user

        # Send notification to admins
        admins = User.get_admins()
        admin_emails = User.get_admin_emails()
        
        title = f"Exempted Vehicle Reported"
        message = f"Agent {agent.email} has reported an exempted vehicle ({vehicle.plate_number}) on the road. Reason: {reason}"
        
        for admin in admins:
            create_notification(
                recipient=admin,
                title=title,
                message=message,
                notification_type='general'
            )
        
        if admin_emails:
            send_email(
                to=list(admin_emails),
                subject=title,
                html=f"<p>{message}</p>"
            )

        return Response({"detail": "Report submitted successfully."}, status=status.HTTP_200_OK)