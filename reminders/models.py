from datetime import timedelta
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from patients.models import PatientProfile


class Reminder(models.Model):
    """
    Caregiver-managed reminders for elderly patients.
    Supports 3 distinct clinical categories: Medication, Appointment, Daily Routine.
    Supports recurrence without duplicates and timezone-aware status tracking.
    """

    class Category(models.TextChoices):
        MEDICATION = 'MEDICATION', 'Medication'
        APPOINTMENT = 'APPOINTMENT', 'Appointment'
        ROUTINE = 'ROUTINE', 'Daily Routine'

    class RepeatPattern(models.TextChoices):
        ONCE = 'ONCE', 'Once'
        DAILY = 'DAILY', 'Daily'
        WEEKLY = 'WEEKLY', 'Weekly'
        CUSTOM = 'CUSTOM', 'Custom'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        DONE = 'DONE', 'Done'
        MISSED = 'MISSED', 'Missed'

    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name='reminders',
        help_text="The patient this reminder is assigned to."
    )
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.ROUTINE,
        help_text="Type of reminder."
    )
    title = models.CharField(
        max_length=200,
        help_text="Short, recognizable title (e.g., Blood Pressure Medicine, Evening Walk)"
    )
    description = models.TextField(
        blank=True,
        help_text="Detailed instructions, dosage, or caregiver notes."
    )
    reminder_datetime = models.DateTimeField(
        help_text="Scheduled date and time (timezone aware)."
    )
    repeat_pattern = models.CharField(
        max_length=20,
        choices=RepeatPattern.choices,
        default=RepeatPattern.ONCE,
        help_text="Repeat schedule."
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        help_text="Status of the reminder."
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_reminders',
        help_text="Caregiver who set up this reminder."
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Exact timestamp when the patient or caregiver marked it completed."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['reminder_datetime']
        indexes = [
            models.Index(fields=['patient', 'reminder_datetime']),
            models.Index(fields=['status']),
            models.Index(fields=['category']),
        ]
        verbose_name = 'Reminder'
        verbose_name_plural = 'Reminders'

    def __str__(self):
        return f"[{self.get_category_display()}] {self.title} - {self.patient.full_name} ({self.get_status_display()})"

    def clean(self):
        super().clean()
        if not self.reminder_datetime:
            raise ValidationError({'reminder_datetime': 'Please specify a valid scheduled date and time.'})

    @property
    def is_due_or_past(self):
        return self.reminder_datetime <= timezone.now()

    def mark_as_done(self):
        """Marks reminder completed and generates the next recurring instance safely."""
        self.status = self.Status.DONE
        self.completed_at = timezone.now()
        self.save()

        # Generate next occurrence for recurring patterns without duplicating
        next_reminder = self.generate_next_recurrence()
        return next_reminder

    def update_missed_status(self):
        """Sets status to MISSED if pending and its scheduled time has passed."""
        if self.status == self.Status.PENDING and self.reminder_datetime < timezone.now():
            self.status = self.Status.MISSED
            self.save(update_fields=['status', 'updated_at'])
            return True
        return False

    def generate_next_recurrence(self):
        """Generates next recurring reminder safely if not already present."""
        if self.repeat_pattern == self.RepeatPattern.ONCE:
            return None

        if self.repeat_pattern == self.RepeatPattern.DAILY:
            next_dt = self.reminder_datetime + timedelta(days=1)
        elif self.repeat_pattern == self.RepeatPattern.WEEKLY:
            next_dt = self.reminder_datetime + timedelta(weeks=1)
        elif self.repeat_pattern == self.RepeatPattern.CUSTOM:
            next_dt = self.reminder_datetime + timedelta(days=2)
        else:
            return None

        # Guard against duplicate reminder generation
        duplicate_exists = Reminder.objects.filter(
            patient=self.patient,
            title=self.title,
            category=self.category,
            reminder_datetime=next_dt
        ).exists()

        if not duplicate_exists:
            return Reminder.objects.create(
                patient=self.patient,
                category=self.category,
                title=self.title,
                description=self.description,
                reminder_datetime=next_dt,
                repeat_pattern=self.repeat_pattern,
                status=self.Status.PENDING,
                created_by=self.created_by
            )
        return None
