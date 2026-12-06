from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models


class PatientProfile(models.Model):
    """
    Detailed medical, personal, and cognitive profile for an elderly dementia patient.
    Linked One-to-One with the custom User model (role='PATIENT').
    """

    class DementiaStage(models.TextChoices):
        EARLY = 'EARLY', 'Early Stage (Mild)'
        MIDDLE = 'MIDDLE', 'Middle Stage (Moderate)'
        ADVANCED = 'ADVANCED', 'Advanced Stage (Severe)'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='patient_profile',
        limit_choices_to={'role': 'PATIENT'},
        help_text="The underlying patient account."
    )
    age = models.PositiveIntegerField(
        validators=[MinValueValidator(30), MaxValueValidator(125)],
        help_text="Patient's age in years."
    )
    dementia_stage = models.CharField(
        max_length=20,
        choices=DementiaStage.choices,
        default=DementiaStage.EARLY,
        help_text="Current dementia severity stage."
    )
    preferred_language = models.CharField(
        max_length=50,
        default='English',
        help_text="Primary spoken/understood language (e.g., Assamese, Bengali, Manipuri, Hindi, English)."
    )
    interests_and_hobbies = models.TextField(
        blank=True,
        help_text="Familiar topics, favorite music, childhood memories, folklore, tea garden reminiscence."
    )
    emergency_contact_name = models.CharField(
        max_length=100,
        help_text="Name of primary contact for distress or wandering."
    )
    emergency_contact_number = models.CharField(
        max_length=20,
        help_text="Phone number for emergency contact."
    )
    address = models.TextField(
        blank=True,
        help_text="Residential address or care facility in North Eastern India."
    )
    profile_photo = models.ImageField(
        upload_to='patient_profiles/',
        blank=True,
        null=True,
        help_text="High-visibility portrait photo for familiarity and caregiver recognition."
    )

    # Optional Voice Assistance & Audio Preferences
    voice_assistance_enabled = models.BooleanField(
        default=True,
        help_text="Whether voice assistance and spoken announcements are enabled."
    )
    voice_speed = models.FloatField(
        default=0.9,
        blank=True,
        validators=[MinValueValidator(0.5), MaxValueValidator(1.5)],
        help_text="Spoken audio rate (0.8 - 1.0 is calming for elderly dementia patients)."
    )
    voice_language = models.CharField(
        max_length=20,
        default='en',
        blank=True,
        choices=[
            ('en', 'English'),
            ('as', 'Assamese (অসমীয়া)'),
            ('hi', 'Hindi (हिन्दी)'),
        ],
        help_text="Spoken voice language preference."
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    caregivers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        through='CaregiverPatientRelationship',
        related_name='managed_patients',
        blank=True,
        help_text="Caregivers authorized to monitor and manage this patient."
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Patient Profile'
        verbose_name_plural = 'Patient Profiles'

    def __str__(self):
        name = self.user.get_full_name() or self.user.username
        return f"{name} - {self.get_dementia_stage_display()}"

    @property
    def full_name(self):
        return self.user.get_full_name() or self.user.username


class CaregiverPatientRelationship(models.Model):
    """
    Explicit relationship mapping between a Caregiver and a Patient.
    Supports 1-to-many and many-to-many caregiving networks with ownership metadata.
    """

    caregiver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='caregiver_relationships',
        limit_choices_to={'role': 'CAREGIVER'}
    )
    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name='patient_relationships'
    )
    relationship_type = models.CharField(
        max_length=50,
        blank=True,
        default='Family Caregiver',
        help_text="Relationship to patient (e.g. Daughter, Son, Spouse, Professional Caregiver)"
    )
    is_primary = models.BooleanField(
        default=True,
        help_text="Indicates whether this caregiver is the primary emergency caregiver."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('caregiver', 'patient')
        ordering = ['-is_primary', '-created_at']
        verbose_name = 'Caregiver-Patient Relationship'
        verbose_name_plural = 'Caregiver-Patient Relationships'

    def __str__(self):
        return f"{self.caregiver.username} manages {self.patient.full_name} ({self.relationship_type})"
