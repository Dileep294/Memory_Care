from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import FamiliarPerson, LifeMemory


@admin.register(FamiliarPerson)
class FamiliarPersonAdmin(admin.ModelAdmin):
    list_display = ('name', 'relationship', 'patient', 'created_by', 'created_at')
    list_filter = ('relationship', 'created_at')
    search_fields = (
        'name',
        'short_description',
        'patient__user__username',
        'patient__user__first_name',
        'patient__user__last_name',
        'created_by__username',
    )
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('patient', 'name')

    fieldsets = (
        (_('Person Identification'), {
            'fields': ('patient', 'name', 'relationship', 'short_description')
        }),
        (_('Photographs & Audio Greetings'), {
            'fields': ('photo', 'voice_sample')
        }),
        (_('Caregiver Ownership & Audit'), {
            'fields': ('created_by', 'created_at', 'updated_at')
        }),
    )


@admin.register(LifeMemory)
class LifeMemoryAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'patient',
        'category',
        'festival_name',
        'event_date',
        'created_by',
        'created_at',
    )
    list_filter = ('category', 'festival_name', 'created_at')
    search_fields = (
        'title',
        'description',
        'festival_name',
        'patient__user__username',
        'patient__user__first_name',
        'patient__user__last_name',
    )
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)

    fieldsets = (
        (_('Life Story Details'), {
            'fields': ('patient', 'title', 'category', 'event_date', 'description')
        }),
        (_('Cultural & Festival Context'), {
            'fields': ('festival_name',)
        }),
        (_('Media Assets'), {
            'fields': ('story_image', 'audio_narration')
        }),
        (_('Caregiver Ownership & Audit'), {
            'fields': ('created_by', 'created_at', 'updated_at')
        }),
    )
