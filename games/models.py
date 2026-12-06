from django.db import models
from django.utils import timezone
from patients.models import PatientProfile


class Game(models.Model):
    """
    Cognitive game catalog defining categories, difficulty levels, and patient instructions.
    Designed to host multiple cognitive exercises (Visual Memory, Word Recall, Pattern Matching).
    """

    class Category(models.TextChoices):
        MEMORY = 'MEMORY', 'Visual & Sensory Memory'
        RECALL = 'RECALL', 'Object & Cultural Recall'
        PATTERN = 'PATTERN', 'Pattern & Order Recognition'
        ORIENTATION = 'ORIENTATION', 'Daily Orientation & Awareness'
        ATTENTION = 'ATTENTION', 'Attention & Focus'
        REMINISCENCE = 'REMINISCENCE', 'Cultural Reminiscence'

    class Difficulty(models.TextChoices):
        EASY = 'EASY', 'Easy (Gentle)'
        MEDIUM = 'MEDIUM', 'Medium (Moderate)'
        HARD = 'HARD', 'Hard (Challenging)'

    title = models.CharField(max_length=150, help_text="Display title for the game.")
    slug = models.SlugField(unique=True, help_text="Unique URL identifier.")
    description = models.TextField(help_text="Overview of the cognitive goal.")
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        default=Category.MEMORY,
        help_text="Cognitive focus area."
    )
    difficulty_level = models.CharField(
        max_length=20,
        choices=Difficulty.choices,
        default=Difficulty.EASY,
        help_text="Base difficulty setting."
    )
    instructions = models.TextField(
        help_text="Step-by-step instructions in simple, comforting language."
    )
    thumbnail = models.ImageField(
        upload_to='games/thumbnails/',
        blank=True,
        null=True,
        help_text="Game preview image."
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this activity is available to patients."
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['title']
        verbose_name = 'Cognitive Game'
        verbose_name_plural = 'Cognitive Games'

    def __str__(self):
        return f"{self.title} ({self.get_difficulty_level_display()})"


class GameSession(models.Model):
    """
    Records performance telemetry, mistakes, duration, and score for every game session.
    Provides data foundation for AI difficulty adaptation and clinical analytics.
    """

    class CompletionStatus(models.TextChoices):
        COMPLETED = 'COMPLETED', 'Completed'
        ABANDONED = 'ABANDONED', 'Abandoned'

    patient = models.ForeignKey(
        PatientProfile,
        on_delete=models.CASCADE,
        related_name='game_sessions',
        help_text="The patient who played this session."
    )
    game = models.ForeignKey(
        Game,
        on_delete=models.CASCADE,
        related_name='sessions',
        help_text="The cognitive activity played."
    )
    score = models.PositiveIntegerField(
        default=0,
        help_text="Points scored by the patient."
    )
    max_score = models.PositiveIntegerField(
        default=100,
        help_text="Maximum possible score for this configuration."
    )
    time_taken_seconds = models.PositiveIntegerField(
        default=0,
        help_text="Duration of gameplay in seconds."
    )
    mistakes_count = models.PositiveIntegerField(
        default=0,
        help_text="Total number of erroneous taps or mismatches."
    )
    difficulty_level = models.CharField(
        max_length=20,
        choices=Game.Difficulty.choices,
        default=Game.Difficulty.EASY,
        help_text="Difficulty setting during this session."
    )
    session_date = models.DateTimeField(
        default=timezone.now,
        help_text="Date and time when the session occurred."
    )
    completion_status = models.CharField(
        max_length=20,
        choices=CompletionStatus.choices,
        default=CompletionStatus.COMPLETED,
        help_text="Whether the session was finished or exited early."
    )

    class Meta:
        ordering = ['-session_date']
        indexes = [
            models.Index(fields=['patient', 'session_date']),
            models.Index(fields=['game', 'difficulty_level']),
        ]
        verbose_name = 'Game Session'
        verbose_name_plural = 'Game Sessions'

    def __str__(self):
        return f"{self.patient.full_name} - {self.game.title}: {self.score}/{self.max_score} ({self.completion_status})"

    @property
    def percentage_score(self):
        if self.max_score > 0:
            return round((self.score / self.max_score) * 100, 1)
        return 0.0


class ContentItem(models.Model):
    """
    Culturally familiar memory items, objects, festivals, and foods of North Eastern India.
    Supports multilingual translations (English, Assamese, Hindi, Manipuri, Bengali).
    Used dynamically by cognitive mini-games for recall and matching.
    """

    class Category(models.TextChoices):
        TRADITIONAL_OBJECT = 'TRADITIONAL_OBJECT', 'Traditional Object & Attire'
        FOOD = 'FOOD', 'Traditional Food & Sweets'
        FESTIVAL = 'FESTIVAL', 'Festival & Dance'
        NATURE_ANIMAL = 'NATURE_ANIMAL', 'Nature, Animals & Landscapes'
        HOUSEHOLD = 'HOUSEHOLD', 'Familiar Everyday Items'

    class Difficulty(models.TextChoices):
        EASY = 'EASY', 'Easy (Everyday Familiar)'
        MEDIUM = 'MEDIUM', 'Medium (Cultural Common)'
        HARD = 'HARD', 'Hard (Detailed Heritage)'

    name = models.CharField(
        max_length=100,
        help_text="Primary name of the item (e.g., Gamosa, Japi, Rhino of Kaziranga)."
    )
    category = models.CharField(
        max_length=30,
        choices=Category.choices,
        default=Category.TRADITIONAL_OBJECT
    )
    image = models.ImageField(
        upload_to='games/content/',
        blank=True,
        null=True,
        help_text="Visual illustration or archival photograph."
    )
    english_translation = models.CharField(
        max_length=150,
        help_text="English name or translation."
    )
    assamese_translation = models.CharField(
        max_length=150,
        help_text="Assamese name (e.g. গামোচা, জাপি, পেঁপা, তিল পিঠা)."
    )
    hindi_translation = models.CharField(
        max_length=150,
        help_text="Hindi name or transliteration."
    )
    manipuri_translation = models.CharField(
        max_length=150,
        blank=True,
        help_text="Manipuri / Meiteilon name (optional)."
    )
    bengali_translation = models.CharField(
        max_length=150,
        blank=True,
        help_text="Bengali name (optional)."
    )
    difficulty_level = models.CharField(
        max_length=20,
        choices=Difficulty.choices,
        default=Difficulty.EASY
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this item is eligible for cognitive games."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Cultural Content Item'
        verbose_name_plural = 'Cultural Content Items'

    def __str__(self):
        return f"{self.name} ({self.assamese_translation} / {self.english_translation})"
