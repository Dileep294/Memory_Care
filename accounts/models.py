from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom user model for MemoryCare platform supporting 4 distinct roles:
    - Patient: Elderly dementia patient accessing cognitive games & memories
    - Caregiver: Family member or support person managing patient daily care
    - Doctor: Medical professional monitoring cognitive scores and progress
    - Admin: System administrator overseeing platform safety and operations
    """

    class Role(models.TextChoices):
        PATIENT = 'PATIENT', 'Patient'
        CAREGIVER = 'CAREGIVER', 'Caregiver'
        DOCTOR = 'DOCTOR', 'Doctor'
        ADMIN = 'ADMIN', 'Admin'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.PATIENT,
        help_text="Designates the user's primary role within MemoryCare."
    )
    phone_number = models.CharField(max_length=20, blank=True, help_text="Contact number")
    emergency_contact_name = models.CharField(max_length=100, blank=True, help_text="Name of emergency contact person")
    emergency_contact_phone = models.CharField(max_length=20, blank=True, help_text="Emergency phone number")
    relationship_to_patient = models.CharField(max_length=50, blank=True, help_text="e.g. Son, Daughter, Spouse, Professional Caregiver")
    preferred_language = models.CharField(max_length=50, default='English', help_text="Primary language for audio/visual prompts")
    date_of_birth = models.DateField(null=True, blank=True)

    @property
    def is_patient(self):
        return self.role == self.Role.PATIENT

    @property
    def is_caregiver(self):
        return self.role == self.Role.CAREGIVER

    @property
    def is_doctor(self):
        return self.role == self.Role.DOCTOR

    @property
    def is_admin_role(self):
        return self.role == self.Role.ADMIN or self.is_superuser

    def save(self, *args, **kwargs):
        # Automatically align superusers with the ADMIN role
        if self.is_superuser and self.role != self.Role.ADMIN:
            self.role = self.Role.ADMIN
        super().save(*args, **kwargs)

    def __str__(self):
        full_name = self.get_full_name()
        display = full_name if full_name else self.username
        return f"{display} ({self.get_role_display()})"
