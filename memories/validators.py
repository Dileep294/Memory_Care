import os
from django.core.exceptions import ValidationError
from PIL import Image

MAX_IMAGE_SIZE_MB = 5
MAX_AUDIO_SIZE_MB = 15

ALLOWED_IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp']
ALLOWED_AUDIO_EXTENSIONS = ['.mp3', '.wav', '.m4a', '.ogg', '.aac']


def validate_image_file(file):
    """
    Validates that the uploaded file has a permissible image extension,
    does not exceed the maximum allowed size, and is a valid image.
    """
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            f"Unsupported image format ({ext}). Allowed formats are: {', '.join(ALLOWED_IMAGE_EXTENSIONS)}."
        )

    if file.size > MAX_IMAGE_SIZE_MB * 1024 * 1024:
        raise ValidationError(
            f"Image file size exceeds {MAX_IMAGE_SIZE_MB}MB limit. Please upload a smaller image."
        )

    try:
        image = Image.open(file)
        image.verify()
    except Exception:
        raise ValidationError("The uploaded file is not a valid or readable image.")


def validate_audio_file(file):
    """
    Validates audio file extension and restricts file size for voice notes.
    """
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise ValidationError(
            f"Unsupported audio format ({ext}). Allowed formats are: {', '.join(ALLOWED_AUDIO_EXTENSIONS)}."
        )

    if file.size > MAX_AUDIO_SIZE_MB * 1024 * 1024:
        raise ValidationError(
            f"Audio file size exceeds {MAX_AUDIO_SIZE_MB}MB limit. Please upload a shorter voice note."
        )
