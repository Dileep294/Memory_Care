from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """
    Accessible, role-oriented admin customization for MemoryCare User model.
    Organizes permissions, dementia care roles, and contact details.
    """
    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'role',
        'preferred_language',
        'phone_number',
        'is_active',
        'is_staff',
    )
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active', 'preferred_language')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'phone_number')
    ordering = ('username',)
    readonly_fields = ('last_login', 'date_joined')

    fieldsets = (
        (_('Account Credentials'), {
            'fields': ('username', 'password')
        }),
        (_('Personal Information'), {
            'fields': ('first_name', 'last_name', 'email', 'phone_number', 'date_of_birth')
        }),
        (_('MemoryCare Role & Language'), {
            'fields': (
                'role',
                'preferred_language',
                'relationship_to_patient',
                'emergency_contact_name',
                'emergency_contact_phone',
            )
        }),
        (_('Permissions & Access'), {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
            'classes': ('collapse',),
        }),
        (_('Important Dates'), {
            'fields': ('last_login', 'date_joined'),
            'classes': ('collapse',),
        }),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (_('MemoryCare Role Details'), {
            'fields': (
                'role',
                'preferred_language',
                'phone_number',
                'emergency_contact_name',
                'emergency_contact_phone',
                'relationship_to_patient',
            )
        }),
    )
