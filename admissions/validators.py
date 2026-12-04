from django.core.exceptions import ValidationError
from django.utils import timezone


# ==============================================================================
# 1. ADMISSION FIELD VALIDATORS
# ==============================================================================

def validate_admission_date(value):
    """
    Validates that the provided admission date does not occur in the future 
    relative to the current system date.
    """
    # Check if the admission date is later than today's date
    if value and value > timezone.now().date():
        raise ValidationError("Admission date cannot be in the future!")


def validate_positive_fee(value):
    """
    Validates that the admission fee is non-negative 
    (must be zero or a positive amount).
    """
    # Check if the fee value is explicitly provided and less than zero
    if value is not None and value < 0:
        raise ValidationError("Admission fee must be zero or greater and cannot be negative!")