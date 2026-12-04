from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils import timezone


# ==============================================================================
# 1. REGEX-BASED FIELD VALIDATORS
# ==============================================================================

# Validates CNIC or B-Form identification numbers against standard formatting (e.g., 35202-1234567-1)
validate_cnic = RegexValidator(
    regex=r'^\d{5}-\d{7}-\d{1}$',
    message="Please enter the CNIC or B-Form in this format: 12345-1234567-1"
)

# Validates Pakistani phone numbers matching domestic or international formats (e.g., 03001234567 or +923001234567)
validate_phone = RegexValidator(
    regex=r'^(?:\+92|0)\d{10}$',
    message="Please enter the phone number in this format: 03001234567 or +923001234567"
)

# Ensures input values contain only alphabetic characters and spaces
validate_name = RegexValidator(
    regex=r'^[a-zA-Z\s]+$',
    message="The name must contain only alphabets and spaces."
)


# ==============================================================================
# 2. CUSTOM FUNCTION-BASED VALIDATORS
# ==============================================================================

def validate_date_of_birth(value):
    """
    Ensures that the provided date of birth does not occur in the future 
    relative to the current system date.
    """
    if value and value > timezone.now().date():
        raise ValidationError("Date of birth cannot be in the future!")


# ==============================================================================
# 3. STRING UTILITY FUNCTIONS
# ==============================================================================

def title_case(value):
    """
    Converts and standardizes an input string into title case format 
    (capitalizing the first letter of each word).
    """
    value = value.title()
    return value