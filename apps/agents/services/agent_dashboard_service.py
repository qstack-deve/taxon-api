from django.utils import timezone
from datetime import timedelta
from apps.core.models import Vehicle, Payment, VehicleExemption
from apps.users.models.users import User

def get_agent_dashboard_data(agent: User, period: str = 'today'):
    now = timezone.now()
    
    if period == 'today':
        start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == 'this_week':
        start_date = now - timedelta(days=now.weekday())
        start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == 'this_month':
        start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    else:
        start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)

    end_date = now

    # Get agent's activities
    vehicles_assessed = Vehicle.objects.filter(created_by=agent, created_at__range=(start_date, end_date)).count()
    payments = Payment.objects.filter(collected_by__user=agent, timestamp__range=(start_date, end_date))
    exemptions_created = VehicleExemption.objects.filter(requested_by=agent, created_at__range=(start_date, end_date)).count()
    
    total_collected = sum(payment.amount for payment in payments)
    average_collected = total_collected / payments.count() if payments.count() > 0 else 0

    # Get recent activities
    recent_activities = []
    
    recent_vehicles = Vehicle.objects.filter(created_by=agent).order_by('-created_at')[:5]
    for vehicle in recent_vehicles:
        recent_activities.append({
            'type': 'Vehicle Assessed',
            'details': f'Vehicle with plate number {vehicle.plate_number} was assessed.',
            'timestamp': vehicle.created_at
        })

    recent_payments = Payment.objects.filter(collected_by__user=agent).order_by('-timestamp')[:5]
    for payment in recent_payments:
        recent_activities.append({
            'type': 'Payment Collected',
            'details': f'Collected {payment.amount} from vehicle with plate number {payment.vehicle.plate_number}.',
            'timestamp': payment.timestamp
        })
        
    recent_exemptions = VehicleExemption.objects.filter(requested_by=agent).order_by('-created_at')[:5]
    for exemption in recent_exemptions:
        recent_activities.append({
            'type': 'Exemption Created',
            'details': f'Exemption requested for vehicle with plate number {exemption.vehicle.plate_number}.',
            'timestamp': exemption.created_at
        })

    recent_activities = sorted(recent_activities, key=lambda activity: activity['timestamp'], reverse=True)[:5]

    return {
        'vehicles_assessed': vehicles_assessed,
        'total_collected': total_collected,
        'exemptions_created': exemptions_created,
        'average_collected': average_collected,
        'recent_activities': recent_activities
    }