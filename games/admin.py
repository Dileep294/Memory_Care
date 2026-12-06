from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Game, GameSession, ContentItem


@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('title', 'slug', 'category', 'difficulty_level', 'is_active', 'created_at')
    list_filter = ('category', 'difficulty_level', 'is_active')
    search_fields = ('title', 'description', 'instructions')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('title',)

    fieldsets = (
        (_('Game Identity'), {
            'fields': ('title', 'slug', 'category', 'difficulty_level', 'thumbnail', 'is_active')
        }),
        (_('Instructions & Clinical Intent'), {
            'fields': ('description', 'instructions')
        }),
        (_('Audit Timestamps'), {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(GameSession)
class GameSessionAdmin(admin.ModelAdmin):
    list_display = (
        'patient',
        'game',
        'score',
        'max_score',
        'time_taken_seconds',
        'mistakes_count',
        'difficulty_level',
        'completion_status',
        'session_date',
    )
    list_filter = ('game', 'difficulty_level', 'completion_status', 'session_date')
    search_fields = (
        'patient__user__username',
        'patient__user__first_name',
        'patient__user__last_name',
        'game__title',
    )
    readonly_fields = ('session_date',)
    date_hierarchy = 'session_date'
    ordering = ('-session_date',)

    fieldsets = (
        (_('Session Overview'), {
            'fields': ('patient', 'game', 'completion_status', 'session_date')
        }),
        (_('Performance Telemetry'), {
            'fields': ('score', 'max_score', 'time_taken_seconds', 'mistakes_count', 'difficulty_level')
        }),
    )


@admin.register(ContentItem)
class ContentItemAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'category',
        'english_translation',
        'assamese_translation',
        'hindi_translation',
        'difficulty_level',
        'is_active',
    )
    list_filter = ('category', 'difficulty_level', 'is_active')
    search_fields = (
        'name',
        'english_translation',
        'assamese_translation',
        'hindi_translation',
    )
    ordering = ('category', 'name')

    fieldsets = (
        (_('Cultural Object Details'), {
            'fields': ('name', 'category', 'difficulty_level', 'image', 'is_active')
        }),
        (_('Multilingual Translations'), {
            'fields': (
                'english_translation',
                'assamese_translation',
                'hindi_translation',
                'additional_translations',
            )
        }),
    )
