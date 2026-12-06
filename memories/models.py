import os
import uuid
from django.conf import settings
from django.db import models
from patients.models import PatientProfile
from .validators import validate_image_file, validate_audio_file


def get_safe_upload_path(instance, filename, subfolder):
    """Generates an isolated, collision-free, safe file path organized by patient ID."""
    ext = os.path.splitext(filename)[1].lower()
    unique_name = f"{uuid.uuid4().hex[:12]}{ext}"
    patient_id = instance.patient_id if hasattr(instance, 'patient_id') else 'shared'
    return os.path.join('memories', f"patient_{patient_id}", subfolder, unique_name)


def person_photo_path(instance, filename):
    return get_safe_upload_path(instance, filename, 'people_photos')


def person_voice_path(instance, filename):
    return get_safe_upload_path(instance, filename, 'people_voice')


def memory_photo_path(instance, filename):
    return get_safe_upload_path(instance, filename, 'story_photos')


def memory_voice_path(instance, filename):
    return get_safe_upload_path(instance, filename, 'story_voice')


class FamiliarPerson(models.Model):
    """
    "People I Know" Album:
    Helps dementia patients recognize family members, close friends, and caregivers
    using high-visibility portraits, familiar relationship tags, descriptions, and audio notes.
    """

    RELATIONSHIP_CHOICES = [
        ('Daughter', 'Daughter'),
        ('Son', 'Son'),
        ('Spouse', 'Spouse / Partner'),
        ('Grandchild', 'Grandchild'),
        ('Brother', 'Brother'),
        ('Sister', 'Sister'),
        ('Close Friend', 'Close Friend'),
        ('Doctor / Nurse', 'Doctor / Nurse'),
        ('Neighbor', 'Neighbor'),
        ('Other Relative', 'Other Relative'),
    ]

    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name='familiar_people',
        help_text="Patient who knows this person."
    )
    name = models.CharField(
        max_length=150,
        help_text="Full or familiar affectionate name (e.g., 'Ananya (Bonty)', 'Grandson Rahul')"
    )
    relationship = models.CharField(
        max_length=50,
        choices=RELATIONSHIP_CHOICES,
        default='Daughter',
        help_text="Relationship to the patient."
    )
    photograph = models.ImageField(
        upload_to=person_photo_path,
        validators=[validate_image_file],
        help_text="Clear face photo for recognition."
    )
    short_description = models.TextField(
        help_text="Familiar cues and memory prompts (e.g. 'Lives in Guwahati, loves making Masor Tenga with you, visits every Sunday')."
    )
    voice_note = models.FileField(
        upload_to=person_voice_path,
        blank=True,
        null=True,
        validators=[validate_audio_file],
        help_text="Optional warm voice greeting from this person (e.g., 'Hello Deuta, this is Bonty...')."
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_people',
        help_text="Caregiver who created this entry."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Familiar Person'
        verbose_name_plural = 'People I Know'

    def __str__(self):
        return f"{self.name} ({self.relationship}) - {self.patient.full_name}"


class LifeMemory(models.Model):
    """
    "Life Story and Memories" Album:
    Stores cherished personal milestones, family celebrations, and regional cultural events
    (Bihu, Hornbill Festival, Losar, Wangala, etc.) for gentle reminiscence therapy.
    """

    class Category(models.TextChoices):
        CULTURAL_FESTIVAL = 'CULTURAL_FESTIVAL', 'Cultural Festival & Tradition'
        FAMILY_MILESTONE = 'FAMILY_MILESTONE', 'Family Milestone & Celebration'
        CHILDHOOD_YOUTH = 'CHILDHOOD_YOUTH', 'Childhood & Growing Up'
        WORK_CAREER = 'WORK_CAREER', 'Career & Life Work'
        PLACES_TRAVEL = 'PLACES_TRAVEL', 'Beloved Places & Travel'
        NATURE_FOLKLORE = 'NATURE_FOLKLORE', 'Tea Gardens, Nature & Folklore'
        OTHER = 'OTHER', 'Other Cherished Memory'

    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name='life_memories',
        help_text="Patient this memory belongs to."
    )
    title = models.CharField(
        max_length=200,
        help_text="Descriptive title (e.g., 'Dancing Rongali Bihu at the Jorhat Ancestral Courtyard')"
    )
    description = models.TextField(
        help_text="The story behind the memory in simple, comforting language."
    )
    photograph = models.ImageField(
        upload_to=memory_photo_path,
        blank=True,
        null=True,
        validators=[validate_image_file],
        help_text="Optional archival photograph or picture representing the event."
    )
    event_date = models.DateField(
        null=True,
        blank=True,
        help_text="Approximate date or year of the memory."
    )
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        default=Category.CULTURAL_FESTIVAL,
        help_text="Memory genre."
    )
    festival_name = models.CharField(
        max_length=100,
        blank=True,
        help_text="e.g. Rongali Bihu, Bhogali Bihu, Hornbill Festival, Losar, Wangala, Chapchar Kut, Durga Puja"
    )
    voice_recording = models.FileField(
        upload_to=memory_voice_path,
        blank=True,
        null=True,
        validators=[validate_audio_file],
        help_text="Optional spoken story or familiar folk song snippet."
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_memories',
        help_text="Caregiver who recorded this memory."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-event_date', '-created_at']
        verbose_name = 'Life Memory'
        verbose_name_plural = 'Life Stories & Memories'

    def __str__(self):
        return f"{self.title} - {self.patient.full_name}"
