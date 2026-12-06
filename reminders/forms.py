from django import forms
from django.utils import timezone
from .models import Reminder


class ReminderForm(forms.ModelForm):
    """Accessible form for caregivers to create and edit patient reminders."""

    reminder_datetime = forms.DateTimeField(
        label="Scheduled Date and Time",
        widget=forms.DateTimeInput(attrs={
            'type': 'datetime-local',
            'class': 'form-control form-control-lg accessible-input'
        }),
        help_text="Select the date and time when this reminder should appear."
    )

    class Meta:
        model = Reminder
        fields = [
            'patient',
            'category',
            'title',
            'description',
            'reminder_datetime',
            'repeat_pattern',
            'status',
        ]
        widgets = {
            'patient': forms.Select(attrs={'class': 'form-select form-select-lg accessible-input'}),
            'category': forms.Select(attrs={'class': 'form-select form-select-lg accessible-input'}),
            'title': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g., Morning Blood Pressure Pill'}),
            'description': forms.Textarea(attrs={'class': 'form-control accessible-input', 'rows': 3, 'placeholder': 'Dosage, meal instructions, or doctor note...'}),
            'repeat_pattern': forms.Select(attrs={'class': 'form-select form-select-lg accessible-input'}),
            'status': forms.Select(attrs={'class': 'form-select form-select-lg accessible-input'}),
        }

    def __init__(self, caregiver_user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Limit patient dropdown to only patients managed by this caregiver (or all for admin)
        if caregiver_user.is_superuser or getattr(caregiver_user, 'role', '') == 'ADMIN':
            from patients.models import PatientProfile
            self.fields['patient'].queryset = PatientProfile.objects.all()
        else:
            self.fields['patient'].queryset = caregiver_user.managed_patients.all()

        # Format initial datetime for datetime-local input
        if self.instance and self.instance.pk and self.instance.reminder_datetime:
            local_dt = timezone.localtime(self.instance.reminder_datetime)
            self.initial['reminder_datetime'] = local_dt.strftime('%Y-%m-%dT%H:%M')
