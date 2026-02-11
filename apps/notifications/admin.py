from django.contrib import admin
from django.utils.html import format_html
from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('recipient_email', 'title', 'read_status', 'notification_type', 'created_at')
    list_filter = ('read', 'notification_type', 'created_at')
    search_fields = ('recipient__email', 'title', 'message')
    readonly_fields = ('id', 'created_at')
    ordering = ('-created_at',)
    list_per_page = 50

    def recipient_email(self, obj):
        return obj.recipient.email
    recipient_email.short_description = 'Recipient'
    recipient_email.admin_order_field = 'recipient__email'

    def read_status(self, obj):
        if obj.read:
            return format_html('<span style="color: green;">Read</span>')
        else:
            return format_html('<span style="color: red;">Unread</span>')
    read_status.short_description = 'Status'

    actions = ['mark_as_read', 'mark_as_unread']

    def mark_as_read(self, request, queryset):
        queryset.update(read=True)
        self.message_user(request, f"{queryset.count()} notifications marked as read.")
    mark_as_read.short_description = "Mark selected notifications as read"

    def mark_as_unread(self, request, queryset):
        queryset.update(read=False)
        self.message_user(request, f"{queryset.count()} notifications marked as unread.")
    mark_as_unread.short_description = "Mark selected notifications as unread"
