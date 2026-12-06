from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Reminder


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'patient',
        'category',
        'reminder_datetime',
        'repeat_pattern',
        'status',
        'created_by',
    )
    list_filter = ('category', 'status', 'repeat_pattern', 'reminder_datetime')
    search_fields = (
        'title',
        'description',
        'patient__user__username',
        'patient__user__first_name',
        'patient__user__last_name',
        'created_by__username',
    )
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'reminder_datetime'
    ordering = ('reminder_datetime',)

    fieldsets = (
        (_('Reminder Information'), {
            'fields': ('patient', 'created_by', 'title', 'description', 'category')
        }),
        (_('Schedule & Recurrence'), {
            'fields': ('reminder_datetime', 'repeat_pattern')
        }),
        (_('Status & Compliance'), {
            'fields': ('status', 'completed_at')
        }),
        (_('Audit Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
