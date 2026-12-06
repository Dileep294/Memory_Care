from django.db import models
from django.utils import timezone
from patients.models import PatientProfile


class ProgressRecord(models.Model):
    """
    Daily aggregated cognitive and clinical adherence progress record for a patient.
    Aggregates data from GameSession and Reminder models to power caregiver analytics.
    Enforces uniqueness per patient per date to prevent duplicate records.
    """

    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name='progress_records',
        help_text="The patient this progress record belongs to."
    )
    date = models.DateField(
        default=timezone.now,
        help_text="Calendar date of the aggregated progress."
    )
    games_played = models.PositiveIntegerField(
        default=0,
        help_text="Total cognitive game sessions completed on this date."
    )
    average_score = models.FloatField(
        default=0.0,
        help_text="Average score across all game sessions on this date (0.0 to 100.0)."
    )
    total_time_spent = models.PositiveIntegerField(
        default=0,
        help_text="Total time spent playing cognitive games in seconds."
    )
    total_mistakes = models.PositiveIntegerField(
        default=0,
        help_text="Total number of erroneous answers/taps across sessions on this date."
    )
    reminders_completed = models.PositiveIntegerField(
        default=0,
        help_text="Total scheduled reminders marked as DONE on this date."
    )
    reminders_missed = models.PositiveIntegerField(
        default=0,
        help_text="Total scheduled reminders marked as MISSED on this date."
    )
    reminder_adherence_percentage = models.FloatField(
        default=0.0,
        help_text="Percentage of scheduled reminders completed on this date (0.0 to 100.0)."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        unique_together = ('patient', 'date')
        indexes = [
            models.Index(fields=['patient', 'date']),
            models.Index(fields=['date']),
        ]
        verbose_name = 'Progress Record'
        verbose_name_plural = 'Progress Records'

    def __str__(self):
        return f"{self.patient.full_name} - {self.date}: {self.games_played} games (Avg: {self.average_score}%), Adherence: {self.reminder_adherence_percentage}%"

    @property
    def total_time_minutes(self):
        return round(self.total_time_spent / 60.0, 1)

    @property
    def formatted_time_spent(self):
        minutes = self.total_time_spent // 60
        seconds = self.total_time_spent % 60
        if minutes >= 60:
            hours = minutes // 60
            remaining_mins = minutes % 60
            return f"{hours}h {remaining_mins}m"
        return f"{minutes}m {seconds}s"
