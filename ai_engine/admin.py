from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import DifficultyRecommendation, Alert


@admin.register(DifficultyRecommendation)
class DifficultyRecommendationAdmin(admin.ModelAdmin):
    list_display = (
        'patient',
        'game',
        'current_difficulty',
        'recommended_difficulty',
        'decision',
        'reason_code',
        'created_at',
    )
    list_filter = ('decision', 'reason_code', 'current_difficulty', 'recommended_difficulty', 'game')
    search_fields = ('patient__user__username', 'patient__user__first_name', 'game__title', 'explanation')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)

    fieldsets = (
        (_('Patient & Game'), {
            'fields': ('patient', 'game')
        }),
        (_('Adaptive Difficulty Calibration'), {
            'fields': ('current_difficulty', 'recommended_difficulty', 'decision', 'reason_code')
        }),
        (_('Clinical Explanation & Baseline Context'), {
            'fields': ('explanation',)
        }),
        (_('Timestamp'), {
            'fields': ('created_at',),
            'classes': ('collapse',),
        }),
    )


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = (
        'patient',
        'alert_type',
        'title',
        'severity',
        'is_read',
        'is_resolved',
        'created_at',
    )
    list_filter = ('alert_type', 'severity', 'is_read', 'is_resolved', 'created_at')
    search_fields = (
        'patient__user__username',
        'patient__user__first_name',
        'patient__user__last_name',
        'title',
        'description',
        'dedup_key',
    )
    readonly_fields = ('created_at', 'dedup_key')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    actions = ['mark_as_resolved', 'mark_as_read']

    fieldsets = (
        (_('Alert Details'), {
            'fields': ('patient', 'alert_type', 'severity', 'title', 'description')
        }),
        (_('Resolution & Status'), {
            'fields': ('is_read', 'is_resolved', 'resolved_at')
        }),
        (_('Audit & Deduplication'), {
            'fields': ('dedup_key', 'created_at'),
            'classes': ('collapse',),
        }),
    )

    @admin.action(description=_('Mark selected alerts as resolved'))
    def mark_as_resolved(self, request, queryset):
        queryset.update(is_resolved=True, is_read=True)

    @admin.action(description=_('Mark selected alerts as read'))
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)

