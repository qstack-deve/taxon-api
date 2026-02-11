from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    VehicleViewSet, 
    PromoteToAgentView,
    PotentialAgentsListView,
    AdminDashboardView,
    AdminFinanceDashboardView,
    AgentDetailView,
    AgentListView,
    ToggleAgentStatusView,
    ClearDebtView,
    
)
from apps.core.exemptions.views import (
    ExemptionCreateView,
    ExemptionRejectView,
    ExemptionApproveView,
    ExemptionListView,
    ExemptionDetailView
)



router = DefaultRouter()
router.register(r'vehicles', VehicleViewSet, basename='admin-vehicles')

urlpatterns = [
    
    path('users/candidates/', PotentialAgentsListView.as_view(), name='agent_candidates'),
    path('users/promote/', PromoteToAgentView.as_view(), name='promote_agent'),

    # agents
    path('agents/', AgentListView.as_view(), name='agent_list'),
    path('agents/<uuid:id>/', AgentDetailView.as_view(), name='agent_detail'),
    path('agents/<uuid:id>/toggle-status/', ToggleAgentStatusView.as_view(), name='suspend_agent'),
    
    # vehicles
    path('vehicles/<uuid:id>/approve/', VehicleViewSet.as_view({'post': 'approve_vehicle'}), name='approve-vehicle'),
    path('vehicles/<uuid:vehicle_id>/clear-debt/', ClearDebtView.as_view(), name='clear-debt'),
    # path("vehicles/finance/", AdminVehicleFinanceListView.as_view()),

    # Dashboard
    path("dashboard/", AdminDashboardView.as_view()),
    path("dashboard/finance/", AdminFinanceDashboardView.as_view()),

    # exemptions
    path('exemptions/', ExemptionListView.as_view(), name='exemption-list'),
    path('exemptions/<int:pk>/', ExemptionDetailView.as_view(), name='exemption-detail'),
    path('exemptions/apply/', ExemptionCreateView.as_view(), name='apply-exemption'),
    # Actions (No Payload)
    path('exemptions/<int:pk>/approve/', ExemptionApproveView.as_view(), name='exemption-approve'),
    path('exemptions/<int:pk>/reject/', ExemptionRejectView.as_view(), name='exemption-reject'),

]


urlpatterns += [
    path('', include(router.urls)),

]