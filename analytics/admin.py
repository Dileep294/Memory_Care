from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import ProgressRecord


@admin.register(ProgressRecord)
class ProgressRecordAdmin(admin.ModelAdmin):
    list_display = (
        'patient',
        'date',
        'games_played',
        'average_score',
        'formatted_time_spent',
        'total_mistakes',
        'reminders_completed',
        'reminders_missed',
        'reminder_adherence_percentage',
        'updated_at',
    )
    list_filter = ('date', 'patient')
    search_fields = (
        'patient__user__username',
        'patient__user__first_name',
        'patient__user__last_name',
    )
    readonly_fields = ('created_at', 'updated_at', 'reminder_adherence_percentage')
    date_hierarchy = 'date'
    ordering = ('-date',)

    fieldsets = (
        (_('Patient & Time Horizon'), {
            'fields': ('patient', 'date')
        }),
        (_('Cognitive Games Telemetry'), {
            'fields': ('games_played', 'average_score', 'total_time_spent_seconds', 'total_mistakes')
        }),
        (_('Medication & Routine Adherence'), {
            'fields': ('reminders_completed', 'reminders_missed', 'reminder_adherence_percentage')
        }),
        (_('Record Audit'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )
