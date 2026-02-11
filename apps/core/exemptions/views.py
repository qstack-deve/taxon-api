from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import get_object_or_404
from django.utils import timezone
from apps.core.models import VehicleExemption
from .serializers import (
    VehicleExemptionCreateSerializer,
    VehicleExemptionListSerializer,
    VehicleExemptionDetailSerializer,
)
from utils.permissions import IsAdmin
from apps.users.models.users import User
from apps.notifications.services import create_notification
from utils.emails import send_email

# 1. LIST EXEMPTIONS
class ExemptionListView(generics.ListAPIView):
    serializer_class = VehicleExemptionListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        # Admin sees all
        if getattr(user, 'role', '') == 'admin':
            return VehicleExemption.objects.all().order_by('-created_at')
        # Agents see requests they made
        elif getattr(user, 'role', '') == 'agent':
            return VehicleExemption.objects.filter(requested_by=user).order_by('-created_at')
        # Taxpayers see their own
        return VehicleExemption.objects.filter(requested_by=user).order_by('-created_at')


# 2. RETRIEVE DETAILS
class ExemptionDetailView(generics.RetrieveAPIView):
    queryset = VehicleExemption.objects.all()
    serializer_class = VehicleExemptionDetailSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = 'pk'


# 3. APPLY FOR EXEMPTION
class ExemptionCreateView(generics.CreateAPIView):
    queryset = VehicleExemption.objects.all()
    serializer_class = VehicleExemptionCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        user = self.request.user
        vehicle = serializer.validated_data.get('vehicle')

        # --- Role Logic ---
        status_value = 'pending'
        approved_by = None

        if getattr(user, 'role', '') == 'admin':
            # Admins auto-approve their own requests
            status_value = 'approved'
            approved_by = user
        
        elif getattr(user, 'role', '') == 'taxpayer':
            # TaxPayers can only request for vehicles they own
            if not vehicle.owner or vehicle.owner.user != user:
                raise PermissionDenied("You can only request exemptions for vehicles you own.")

        exemption = serializer.save(
            requested_by=user,
            status=status_value,
            approved_by=approved_by
        )
        
        if user.role == 'agent':
            # Send notification to admins
            admins = User.get_admins()
            admin_emails = User.get_admin_emails()
            
            title = f"New Exemption Request for {vehicle.plate_number}"
            message = f"Agent {user.email} has requested an exemption for vehicle {vehicle.plate_number} from {exemption.start_date} to {exemption.end_date}. Please review and approve it."
            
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


# APPROVE EXEMPTION (No Payload Required)
class ExemptionApproveView(generics.GenericAPIView):
    queryset = VehicleExemption.objects.all()
    serializer_class = VehicleExemptionDetailSerializer
    permission_classes = [IsAdmin] # Only Admins
    lookup_field = 'pk'

    def post(self, request, *args, **kwargs):
        exemption = self.get_object()

        if exemption.status != 'pending':
            return Response(
                {"error": f"Cannot approve. Current status is {exemption.status}."}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        exemption.status = 'approved'
        exemption.approved_by = request.user
        
        exemption.save()
    
        # Notify the user who requested the exemption
        if exemption.requested_by:
            title = "Exemption Request Approved"
            message = f"Your exemption request for vehicle {exemption.vehicle.plate_number} from {exemption.start_date} to {exemption.end_date} has been approved."
            create_notification(
                recipient=exemption.requested_by,
                title=title,
                message=message,
                notification_type='general'
            )
            send_email(
                to=[exemption.requested_by.email],
                subject=title,
                html=f"<p>{message}</p>"
            )

        # Notify the vehicle owner
        if exemption.vehicle.owner and exemption.vehicle.owner.user != exemption.requested_by:
            title = "Vehicle Exemption Approved"
            message = f"An exemption for your vehicle with plate number {exemption.vehicle.plate_number} from {exemption.start_date} to {exemption.end_date} has been approved."
            create_notification(
                recipient=exemption.vehicle.owner.user,
                title=title,
                message=message,
                notification_type='general'
            )
            send_email(
                to=[exemption.vehicle.owner.user.email],
                subject=title,
                html=f"<p>{message}</p>"
            )

        # Return the updated object
        serializer = self.get_serializer(exemption)
        return Response(serializer.data, status=status.HTTP_200_OK)


# 5. REJECT EXEMPTION (No Payload Required)
class ExemptionRejectView(generics.GenericAPIView):
    queryset = VehicleExemption.objects.all()
    serializer_class = VehicleExemptionDetailSerializer
    permission_classes = [IsAdmin] # Only Admins
    lookup_field = 'pk'

    def post(self, request, *args, **kwargs):
        exemption = self.get_object()

        if exemption.status != 'pending':
            return Response(
                {"error": f"Cannot reject. Current status is {exemption.status}."}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        exemption.status = 'rejected'
        exemption.approved_by = request.user
        exemption.save()

        # Notify the user who requested the exemption
        if exemption.requested_by:
            title = "Exemption Request Rejected"
            message = f"Your exemption request for vehicle {exemption.vehicle.plate_number} from {exemption.start_date} to {exemption.end_date} has been rejected."
            create_notification(
                recipient=exemption.requested_by,
                title=title,
                message=message,
                notification_type='general'
            )
            send_email(
                to=[exemption.requested_by.email],
                subject=title,
                html=f"<p>{message}</p>"
            )

        # Notify the vehicle owner
        if exemption.vehicle.owner and exemption.vehicle.owner.user != exemption.requested_by:
            title = "Vehicle Exemption Rejected"
            message = f"An exemption request for your vehicle with plate number {exemption.vehicle.plate_number} has been rejected."
            create_notification(
                recipient=exemption.vehicle.owner.user,
                title=title,
                message=message,
                notification_type='general'
            )
            send_email(
                to=[exemption.vehicle.owner.user.email],
                subject=title,
                html=f"<p>{message}</p>"
            )

        serializer = self.get_serializer(exemption)
        return Response(serializer.data, status=status.HTTP_200_OK)
