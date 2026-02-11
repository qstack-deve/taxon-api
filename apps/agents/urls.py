from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AgentVehicleViewSet, 
    AgentDashboardView
    
)
from apps.core.exemptions.views import (
    ExemptionCreateView,
    ExemptionListView,
    
)

agent_router = DefaultRouter()
agent_router.register(r'vehicles', AgentVehicleViewSet, basename='agent-vehicles')


urlpatterns = [
    path('', include(agent_router.urls)),
    path('dashboard/', AgentDashboardView.as_view(), name='agent-dashboard'),

    path('exemptions/create/', ExemptionCreateView.as_view(), name='exemption-create'),
    path('exemptions/report/', AgentVehicleViewSet.as_view({'post': 'report_exemption'}), name='exemption-report'),
    path('exemptions/', ExemptionListView.as_view(), name='exemption-list'),
]
