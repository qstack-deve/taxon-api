from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, TaxPayer, Agent, AdminProfile


class TaxPayerInline(admin.StackedInline):
    model = TaxPayer
    can_delete = False
    verbose_name_plural = 'Tax Payer Profile'


class AgentInline(admin.StackedInline):
    model = Agent
    can_delete = False
    verbose_name_plural = 'Agent Profile'


class AdminProfileInline(admin.StackedInline):
    model = AdminProfile
    can_delete = False
    verbose_name_plural = 'Admin Profile'


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    model = User
    list_display = ('email', 'role', 'is_active', 'is_staff', 'created_at')
    list_filter = ('role', 'is_active', 'is_staff', 'created_at')
    search_fields = ('email', 'role')
    ordering = ('-created_at',)
    readonly_fields = ('created_at', 'updated_at')

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('first_name', 'last_name', 'role')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined', 'created_at', 'updated_at')}),
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'role', 'is_active', 'is_staff', 'is_superuser'),
        }),
    )

    inlines = [TaxPayerInline, AgentInline, AdminProfileInline]


@admin.register(TaxPayer)
class TaxPayerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'user_email', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('full_name', 'phone', 'user__email')
    readonly_fields = ('id', 'created_at', 'updated_at')
    ordering = ('-created_at',)

    def user_email(self, obj):
        return obj.user.email if obj.user else 'No User'
    user_email.short_description = 'User Email'


@admin.register(Agent)
class AgentAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'station_location', 'active_status', 'user_email', 'created_at')
    list_filter = ('active_status', 'created_at', 'station_location')
    search_fields = ('full_name', 'phone', 'user__email', 'station_location')
    readonly_fields = ('id', 'created_at', 'updated_at')
    ordering = ('-created_at',)

    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User Email'


@admin.register(AdminProfile)
class AdminProfileAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone', 'user_email', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('full_name', 'phone', 'user__email')
    readonly_fields = ('id', 'created_at', 'updated_at')
    ordering = ('-created_at',)

    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'User Email'