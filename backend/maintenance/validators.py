from django.conf import settings
from django.core.exceptions import ValidationError


def validate_maintenance_photo(uploaded_file):
    max_size = settings.MAINTENANCE_PHOTO_MAX_SIZE_BYTES
    if uploaded_file.size > max_size:
        raise ValidationError(f"La imagen no puede superar {max_size} bytes.")

    image = getattr(uploaded_file, "image", None)
    image_format = getattr(image, "format", None)
    if image_format not in settings.MAINTENANCE_PHOTO_ALLOWED_FORMATS:
        raise ValidationError(
            "El formato de imagen no está permitido. Usa JPEG, PNG o WebP."
        )
