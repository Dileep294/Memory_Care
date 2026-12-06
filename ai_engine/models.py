from django.db import models
from django.utils import timezone
from patients.models import PatientProfile
from games.models import Game


class DifficultyRecommendation(models.Model):
    """
    Explainable, rule-based adaptive difficulty recommendation record.
    Generated after game sessions to tailor cognitive exercises to patient comfort.

    Safety & Ethics Notice:
    This system is designed strictly for engagement, comfort, and personalization.
    It is NEVER a diagnostic tool and MUST NEVER be interpreted as evidence of
    cognitive deterioration.
    """

    class Decision(models.TextChoices):
        INCREASE = 'INCREASE', 'Increase Challenge'
        MAINTAIN = 'MAINTAIN', 'Maintain Current Level'
        DECREASE = 'DECREASE', 'Ease Difficulty (Promote Comfort)'

    class ReasonCode(models.TextChoices):
        INSUFFICIENT_HISTORY = 'INSUFFICIENT_HISTORY', 'Insufficient History Baseline'
        CONSISTENT_HIGH_MASTERY = 'CONSISTENT_HIGH_MASTERY', 'Consistent High Mastery'
        MAX_DIFFICULTY_REACHED = 'MAX_DIFFICULTY_REACHED', 'Maximum Difficulty Level Reached'
        SUSTAINED_CHALLENGE = 'SUSTAINED_CHALLENGE', 'Sustained Challenge (Ease to Restore Comfort)'
        RISING_MISTAKES = 'RISING_MISTAKES', 'Rising Mistake Trend (Ease to Reduce Fatigue)'
        MIN_DIFFICULTY_REACHED = 'MIN_DIFFICULTY_REACHED', 'Gentle Baseline Maintained'
        INCONSISTENT_PERFORMANCE = 'INCONSISTENT_PERFORMANCE', 'Normal Day-to-Day Variance'

    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name='difficulty_recommendations',
        help_text="Patient receiving the difficulty personalization."
    )
    game = models.ForeignKey(
        Game,
        on_delete=models.CASCADE,
        related_name='difficulty_recommendations',
        help_text="Game activity being calibrated."
    )
    current_difficulty = models.CharField(
        max_length=20,
        choices=Game.Difficulty.choices,
        help_text="Difficulty level of the evaluated session window."
    )
    recommended_difficulty = models.CharField(
        max_length=20,
        choices=Game.Difficulty.choices,
        help_text="Recommended next difficulty level."
    )
    decision = models.CharField(
        max_length=20,
        choices=Decision.choices,
        default=Decision.MAINTAIN,
        help_text="Adaptive directional decision."
    )
    reason_code = models.CharField(
        max_length=40,
        choices=ReasonCode.choices,
        default=ReasonCode.INSUFFICIENT_HISTORY,
        help_text="Machine-readable rule identifier explaining the decision."
    )
    explanation = models.TextField(
        help_text="Transparent, compassionate clinical explanation for caregivers."
    )
    metrics_evaluated = models.JSONField(
        default=dict,
        blank=True,
        help_text="Telemetry metrics evaluated across the recent session window."
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        help_text="Timestamp when the recommendation was generated."
    )

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['patient', 'game', '-created_at']),
            models.Index(fields=['created_at']),
        ]
        verbose_name = 'Difficulty Recommendation'
        verbose_name_plural = 'Difficulty Recommendations'

    def __str__(self):
        return f"{self.patient.full_name} - {self.game.title}: {self.current_difficulty} -> {self.recommended_difficulty} ({self.decision})"


class Alert(models.Model):
    """
    Caregiver notification and clinical adherence alert model.
    Generated for engagement drops, performance shifts, missed medications, and missed routines.
    Non-diagnostic: Alerts are informational prompts for caregiver attention and never medical diagnoses.
    """

    class AlertType(models.TextChoices):
        ENGAGEMENT_DROP = 'ENGAGEMENT_DROP', 'Engagement Drop'
        PERFORMANCE_SHIFT = 'PERFORMANCE_SHIFT', 'Personal Performance Shift'
        MISSED_MEDICATION = 'MISSED_MEDICATION', 'Missed Medication Reminder'
        REPEATED_MISSED_ROUTINES = 'REPEATED_MISSED_ROUTINES', 'Repeated Missed Daily Routines'
        GENERAL = 'GENERAL', 'General Advisory'

    class Severity(models.TextChoices):
        INFO = 'INFO', 'Informational'
        WARNING = 'WARNING', 'Attention Needed'
        CRITICAL = 'CRITICAL', 'Urgent / Action Required'

    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name='ai_alerts',
        help_text="Patient this alert pertains to."
    )
    alert_type = models.CharField(
        max_length=30,
        choices=AlertType.choices,
        default=AlertType.GENERAL,
        help_text="Category of event or observation."
    )
    title = models.CharField(
        max_length=200,
        help_text="Short, actionable title for the caregiver."
    )
    description = models.TextField(
        help_text="Clear, explainable description of what was observed."
    )
    severity = models.CharField(
        max_length=15,
        choices=Severity.choices,
        default=Severity.INFO,
        help_text="Clinical urgency level."
    )
    dedup_key = models.CharField(
        max_length=150,
        blank=True,
        help_text="Deduplication key to avoid repeated notifications for the same event."
    )
    created_at = models.DateTimeField(
        default=timezone.now,
        help_text="Timestamp when alert was generated."
    )
    is_read = models.BooleanField(
        default=False,
        help_text="Whether a caregiver has viewed this alert."
    )
    is_resolved = models.BooleanField(
        default=False,
        help_text="Whether the caregiver has resolved or attended to this alert."
    )
    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when the alert was marked resolved."
    )
    context_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Underlying analytical metrics, baseline shift numbers, or reminder IDs."
    )

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['patient', 'is_resolved', '-created_at']),
            models.Index(fields=['alert_type', 'is_resolved']),
            models.Index(fields=['dedup_key']),
        ]
        verbose_name = 'Caregiver Alert'
        verbose_name_plural = 'Caregiver Alerts'

    def __str__(self):
        status = "Resolved" if self.is_resolved else ("Read" if self.is_read else "Unread")
        return f"[{self.severity}] {self.patient.full_name}: {self.title} ({status})"

