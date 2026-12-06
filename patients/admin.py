from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import PatientProfile, CaregiverPatientRelationship


class CaregiverRelationshipInline(admin.TabularInline):
    model = CaregiverPatientRelationship
    extra = 1
    autocomplete_fields = ('caregiver',)
    fields = ('caregiver', 'relationship_type', 'is_primary', 'created_at')
    readonly_fields = ('created_at',)


@admin.register(PatientProfile)
class PatientProfileAdmin(admin.ModelAdmin):
    list_display = (
        'full_name',
        'age',
        'dementia_stage',
        'preferred_language',
        'voice_assistance_enabled',
        'emergency_contact_name',
        'emergency_contact_number',
        'created_at',
    )
    list_filter = ('dementia_stage', 'preferred_language', 'voice_assistance_enabled', 'created_at')
    search_fields = (
        'user__username',
        'user__first_name',
        'user__last_name',
        'emergency_contact_name',
        'emergency_contact_number',
        'address',
    )
    readonly_fields = ('created_at', 'updated_at')
    inlines = [CaregiverRelationshipInline]
    ordering = ('-created_at',)

    fieldsets = (
        (_('Patient Identity'), {
            'fields': ('user', 'profile_photo')
        }),
        (_('Clinical Profile & Background'), {
            'fields': ('age', 'dementia_stage', 'preferred_language', 'address', 'interests_and_hobbies')
        }),
        (_('Voice Assistance & Accessibility Settings'), {
            'fields': ('voice_assistance_enabled', 'voice_speed', 'voice_language')
        }),
        (_('Emergency Contact Details'), {
            'fields': ('emergency_contact_name', 'emergency_contact_number')
        }),
        (_('System Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(CaregiverPatientRelationship)
class CaregiverPatientRelationshipAdmin(admin.ModelAdmin):
    list_display = ('caregiver', 'patient', 'relationship_type', 'is_primary', 'created_at')
    list_filter = ('is_primary', 'relationship_type', 'created_at')
    search_fields = (
        'caregiver__username',
        'caregiver__first_name',
        'caregiver__last_name',
        'patient__user__username',
        'patient__user__first_name',
        'patient__user__last_name',
    )
    readonly_fields = ('created_at',)
    ordering = ('-is_primary', '-created_at')

    fieldsets = (
        (_('Care Relationship'), {
            'fields': ('caregiver', 'patient', 'relationship_type', 'is_primary')
        }),
        (_('Audit Information'), {
            'fields': ('created_at',),
            'classes': ('collapse',),
        }),
    )
