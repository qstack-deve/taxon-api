from .models import (
    Vehicle, Payment, VehicleExemption, FineWaiver, DebtAdjustment, ManualExemption
)

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from decimal import Decimal
from django.db.models import Q


class VehicleExemptionInline(admin.TabularInline):
    model = VehicleExemption
    extra = 0
    readonly_fields = ('created_at', 'updated_at')
    fields = ('start_date', 'end_date', 'reason', 'description', 'status', 'requested_by', 'approved_by', 'created_at', 'updated_at')


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = ('timestamp', 'transaction_id')
    fields = ('amount', 'payment_method', 'payment_status', 'collected_by', 'reference', 'timestamp', 'transaction_id', 'notes')


class FineWaiverInline(admin.TabularInline):
    model = FineWaiver
    extra = 0
    readonly_fields = ('created_at',)
    fields = ('waived_amount', 'reason', 'admin', 'created_at')


class DebtAdjustmentInline(admin.TabularInline):
    model = DebtAdjustment
    extra = 0
    readonly_fields = ('created_at',)
    fields = ('amount', 'reason', 'admin', 'created_at')


class ManualExemptionInline(admin.TabularInline):
    model = ManualExemption
    extra = 0
    readonly_fields = ('created_at', 'days_exempted')
    fields = ('start_date', 'end_date', 'reason', 'admin', 'created_at', 'days_exempted')


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ('plate_number', 'owner_name', 'phone_number', 'is_active', 'is_approved_by_admin', 'compliance_status_display', 'current_exemption_display', 'current_balance_display', 'total_paid_display', 'created_at', 'activated_at')
    list_filter = ('is_active', 'is_approved_by_admin', 'created_at', 'activated_at')
    search_fields = ('plate_number', 'owner_name', 'phone_number')
    readonly_fields = ('id', 'qr_code', 'created_at', 'activated_at', 'days_since_activation', 'exempted_days_count', 'total_expected_revenue', 'total_credits', 'total_paid', 'current_balance', 'balance_without_fine', 'compliance_status', 'current_exemption_display')
    inlines = [VehicleExemptionInline, PaymentInline, FineWaiverInline, DebtAdjustmentInline, ManualExemptionInline]
    ordering = ('-created_at',)
    list_per_page = 25

    def compliance_status_display(self, obj):
        status = obj.compliance_status
        if status == 'compliant':
            return format_html('<span style="color: green;">{}</span>', status.title())
        elif status == 'overdue':
            return format_html('<span style="color: red;">{}</span>', status.title())
        elif status == 'warning':
            return format_html('<span style="color: orange;">{}</span>', status.title())
        return status.title()
    compliance_status_display.short_description = 'Compliance Status'

    def current_exemption_display(self, obj):
        from django.db.models import Q
        exemption = obj.exemptions.filter(
            Q(status='pending') | Q(status='approved')
        ).order_by('-created_at').first()
        if exemption:
            status = exemption.get_status_display()
            reason = exemption.get_reason_display()
            dates = f"{exemption.start_date} to {exemption.end_date}"
            return format_html(f'<span style="color: blue;">{status}</span><br><small>{reason}<br>{dates}</small>')
        return "None"
    current_exemption_display.short_description = 'Current Exemption'

    def current_balance_display(self, obj):
        balance = obj.current_balance
        if balance is None:
            return format_html('₦0.00')
        formatted_balance = f'₦{float(balance):.2f}'
        if balance > 0:
            return format_html('<span style="color: red;">{}</span>', formatted_balance)
        elif balance < 0:
            return format_html('<span style="color: green;">{}</span>', formatted_balance)
        return format_html('{}', formatted_balance)
    current_balance_display.short_description = 'Current Balance'

    def total_paid_display(self, obj):
        paid = obj.total_paid
        if paid is None:
            return format_html('₦0.00')
        return format_html('{}', f'₦{float(paid):.2f}')
    total_paid_display.short_description = 'Total Paid'

    actions = ['approve_vehicles', 'deactivate_vehicles']

    def approve_vehicles(self, request, queryset):
        queryset.update(is_approved_by_admin=True)
        self.message_user(request, f"{queryset.count()} vehicles approved.")
    approve_vehicles.short_description = "Approve selected vehicles"

    def deactivate_vehicles(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f"{queryset.count()} vehicles deactivated.")
    deactivate_vehicles.short_description = "Deactivate selected vehicles"


@admin.register(VehicleExemption)
class VehicleExemptionAdmin(admin.ModelAdmin):
    list_display = ('vehicle_link', 'start_date', 'end_date', 'reason', 'status', 'requested_by', 'approved_by', 'created_at')
    list_filter = ('status', 'reason', 'start_date', 'end_date', 'created_at')
    search_fields = ('vehicle__plate_number', 'reason', 'description')
    readonly_fields = ('created_at', 'updated_at', 'is_approved', 'is_active_exemption')
    ordering = ('-created_at',)

    def vehicle_link(self, obj):
        url = reverse('admin:core_vehicle_change', args=[obj.vehicle.id])
        return format_html('<a href="{}">{}</a>', url, obj.vehicle.plate_number)
    vehicle_link.short_description = 'Vehicle'

    actions = ['approve_exemptions', 'reject_exemptions']

    def approve_exemptions(self, request, queryset):
        queryset.update(status='approved')
        self.message_user(request, f"{queryset.count()} exemptions approved.")
    approve_exemptions.short_description = "Approve selected exemptions"

    def reject_exemptions(self, request, queryset):
        queryset.update(status='rejected')
        self.message_user(request, f"{queryset.count()} exemptions rejected.")
    reject_exemptions.short_description = "Reject selected exemptions"


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('vehicle_link', 'amount_display', 'payment_method', 'payment_status', 'collected_by', 'reference', 'timestamp', 'transaction_id')
    list_filter = ('payment_method', 'payment_status', 'timestamp', 'collected_by')
    search_fields = ('vehicle__plate_number', 'transaction_id', 'reference')
    readonly_fields = ('id', 'timestamp', 'transaction_id', 'reference')
    ordering = ('-timestamp',)

    def vehicle_link(self, obj):
        url = reverse('admin:core_vehicle_change', args=[obj.vehicle.id])
        return format_html('<a href="{}">{}</a>', url, obj.vehicle.plate_number)
    vehicle_link.short_description = 'Vehicle'

    def amount_display(self, obj):
        amount = obj.amount
        if amount is None:
            return format_html('₦0.00')
        return format_html('{}', f'₦{float(amount):.2f}')
    amount_display.short_description = 'Amount'

    actions = ['mark_successful', 'mark_failed']

    def mark_successful(self, request, queryset):
        queryset.filter(payment_status='pending').update(payment_status='success')
        self.message_user(request, f"Payments marked as successful.")
    mark_successful.short_description = "Mark selected payments as successful"

    def mark_failed(self, request, queryset):
        queryset.filter(payment_status='pending').update(payment_status='failed')
        self.message_user(request, f"Payments marked as failed.")
    mark_failed.short_description = "Mark selected payments as failed"


@admin.register(FineWaiver)
class FineWaiverAdmin(admin.ModelAdmin):
    list_display = ('vehicle_link', 'waived_amount_display', 'admin', 'created_at')
    list_filter = ('created_at', 'admin')
    search_fields = ('vehicle__plate_number', 'reason')
    readonly_fields = ('id', 'created_at')
    ordering = ('-created_at',)

    def vehicle_link(self, obj):
        url = reverse('admin:core_vehicle_change', args=[obj.vehicle.id])
        return format_html('<a href="{}">{}</a>', url, obj.vehicle.plate_number)
    vehicle_link.short_description = 'Vehicle'

    def waived_amount_display(self, obj):
        amount = obj.waived_amount
        if amount is None:
            return format_html('₦0.00')
        return format_html('{}', f'₦{float(amount):.2f}')
    waived_amount_display.short_description = 'Waived Amount'


@admin.register(DebtAdjustment)
class DebtAdjustmentAdmin(admin.ModelAdmin):
    list_display = ('vehicle_link', 'amount_display', 'admin', 'created_at')
    list_filter = ('created_at', 'admin')
    search_fields = ('vehicle__plate_number', 'reason')
    readonly_fields = ('id', 'created_at')
    ordering = ('-created_at',)

    def vehicle_link(self, obj):
        url = reverse('admin:core_vehicle_change', args=[obj.vehicle.id])
        return format_html('<a href="{}">{}</a>', url, obj.vehicle.plate_number)
    vehicle_link.short_description = 'Vehicle'

    def amount_display(self, obj):
        amount = obj.amount
        if amount is None:
            return format_html('₦0.00')
        return format_html('{}', f'₦{float(amount):.2f}')
    amount_display.short_description = 'Adjustment Amount'


@admin.register(ManualExemption)
class ManualExemptionAdmin(admin.ModelAdmin):
    list_display = ('vehicle_link', 'start_date', 'end_date', 'days_exempted', 'admin', 'created_at')
    list_filter = ('start_date', 'end_date', 'created_at', 'admin')
    search_fields = ('vehicle__plate_number', 'reason')
    readonly_fields = ('id', 'created_at', 'days_exempted')
    ordering = ('-created_at',)

    def vehicle_link(self, obj):
        url = reverse('admin:core_vehicle_change', args=[obj.vehicle.id])
        return format_html('<a href="{}">{}</a>', url, obj.vehicle.plate_number)
    vehicle_link.short_description = 'Vehicle'
