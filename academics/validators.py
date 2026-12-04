import re
from django.core.exceptions import ValidationError


# ==========================================
# 1. ACADEMIC YEAR VALIDATORS
# ==========================================

def validate_academic_year_format(value):
    """
    Validates that the academic year string strictly follows the 'YYYY-YYYY' format 
    and ensures that the end year is exactly start_year + 1.
    
    Example: 
        - '2026-2027' is VALID.
        - '2026-2028' or '2026' is INVALID.
    """
    # Regex pattern to match exactly 4 digits, a hyphen, and 4 digits
    pattern = r'^\d{4}-\d{4}$'
    if not re.match(pattern, value):
        raise ValidationError("The academic year format must strictly be 'YYYY-YYYY' (e.g., '2026-2027').")
    
    # Parse the string into start and end year integers
    start_year, end_year = map(int, value.split('-'))
    
    # Ensure the academic session spans exactly one year
    if end_year != start_year + 1:
        raise ValidationError(
            f"Invalid academic year. The end year ({end_year}) must be exactly 1 year after the start year ({start_year})."
        )


def validate_next_academic_year(current_year, next_year):
    """
    Validates that next_academic_year is chronologically the immediate successor 
    of current_academic_year.
    """
    # Extract the starting year integers from both academic year strings
    curr_start = int(current_year.split('-')[0])
    next_start = int(next_year.split('-')[0])
    
    # Ensure the next academic year starts exactly one year after the current one
    if next_start != curr_start + 1:
        raise ValidationError(
            f"The next academic year ({next_year}) must immediately follow the current academic year ({current_year})."
        )


# ==========================================
# 2. PROFILE & USER STATUS VALIDATORS
# ==========================================

def validate_active_profile(instance):
    """
    Checks whether the user associated with a profile instance is active.
    Raises a ValidationError if the user is marked as inactive.
    """
    # Ensure the instance exists and has a 'user' attribute attached
    if instance and hasattr(instance, 'user'):
        # Verify active status on the user model
        if not instance.user.is_active:
            raise ValidationError(
                f"This {instance.__class__.__name__} is currently inactive and cannot be assigned."
            )