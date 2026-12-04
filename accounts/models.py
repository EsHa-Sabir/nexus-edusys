from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.core.exceptions import ValidationError
from django.db import models

from .validators import (
    title_case,
    validate_cnic,
    validate_date_of_birth,
    validate_name,
    validate_phone,
)


# ==============================================================================
# 1. GLOBAL CHOICE ENUMERATIONS
# Defines system-wide authorization roles and standard gender choices.
# ==============================================================================

class Role(models.TextChoices):
    """
    Defines system-wide authorization roles for user accounts.
    """
    SUPERADMIN = "SUPERADMIN", "Super Admin"
    ADMIN = "ADMIN", "School Admin"
    TEACHER = "TEACHER", "Teacher"
    STUDENT = "STUDENT", "Student"


class Gender(models.TextChoices):
    """
    Standard gender options for profiles across the institution.
    """
    MALE = "MALE", "Male"
    FEMALE = "FEMALE", "Female"


# ==============================================================================
# 2. CUSTOM USER MANAGER
# Custom manager for handling email-based user registration and authentication.
# ==============================================================================

class CustomUserManager(UserManager):
    """
    Custom manager for handling email-based user registration and administration.
    Replaces standard username authentication with email address verification.
    """

    def create_user(self, email, password=None, **extra_fields):
        """
        Creates and saves a standard user using the provided email and password.
        """
        if not email:
            raise ValueError("An email address is strictly required.")
        
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """
        Creates and saves a system Superuser with full administrative privileges.
        """
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", Role.SUPERADMIN)

        return self.create_user(email, password, **extra_fields)


# ==============================================================================
# 3. BASE USER MODEL
# Primary User model overriding Django's default AbstractUser with email auth.
# ==============================================================================

class User(AbstractUser):
    """
    Primary User model overriding Django's default AbstractUser.
    Configured to use Email as the primary unique identifier for authentication.
    """

    # Unset unused standard AbstractUser fields to streamline model footprint
    username = None
    first_name = None
    last_name = None
    date_joined = None

    # Core authentication and profile fields
    email = models.EmailField(unique=True, blank=True, null=True, editable=False)
    role = models.CharField(max_length=20, choices=Role.choices, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    profile_image = models.ImageField(upload_to="profiles/", null=True, blank=True)

    # Configure authentication mechanics
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    # Assign custom user manager
    objects = CustomUserManager()

    def __str__(self):
        """
        Returns string representation displaying primary email address.
        """
        return self.email if self.email else "No Email"


# ==============================================================================
# 4. SCHOOL ADMIN PROFILE
# Stores administrative staff details and validation rules to prevent lockouts.
# ==============================================================================

class Admin(models.Model):
    """
    Stores detailed profile information for School Administrative staff.
    Includes validation logic to prevent total lockout of active admins.
    """

    class EmploymentStatus(models.TextChoices):
        ACTIVE = "Active", "Active"
        ON_LEAVE = "On Leave", "On Leave"
        RESIGNED = "Resigned", "Resigned"
        TERMINATED = "Terminated", "Terminated"

    # One-to-one mapping with base authentication User account
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="admin_profile",
        null=True,
        blank=True,
        editable=False,
    )

    # Personal and contact attributes with field-level validators
    full_name = models.CharField(max_length=100, validators=[validate_name])
    phone = models.CharField(max_length=15, validators=[validate_phone])
    cnic = models.CharField(max_length=15, unique=True, validators=[validate_cnic])
    address = models.TextField(null=True, blank=True)
    employment_status = models.CharField(
        max_length=20,
        choices=EmploymentStatus.choices,
        default=EmploymentStatus.ACTIVE,
    )

    def clean(self):
        """
        Validates system integrity: ensures at least one Active Admin remains
        when modifying an existing administrative profile.
        """
        if self.pk and self.employment_status != self.EmploymentStatus.ACTIVE:
            # Count remaining active admins excluding the current instance
            active_admins = (
                Admin.objects.filter(employment_status=self.EmploymentStatus.ACTIVE)
                .exclude(pk=self.pk)
                .count()
            )
            if active_admins == 0:
                raise ValidationError({
                    "employment_status": (
                        "At least one active Administrator must exist in the system. "
                        "You cannot deactivate the final active Administrator."
                    )
                })

    def save(self, *args, **kwargs):
        """
        Normalizes full name text case and enforces model validation clean checks
        prior to committing changes to the database.
        """
        self.full_name = title_case(self.full_name)
        # Force validation execution even when saving programmatically outside Forms
        self.full_clean()
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """
        Guards against deletion if this record is the sole remaining active Admin.
        """
        if self.employment_status == self.EmploymentStatus.ACTIVE:
            active_admins = Admin.objects.filter(
                employment_status=self.EmploymentStatus.ACTIVE
            ).count()
            if active_admins <= 1:
                raise ValidationError({
                    "employment_status": (
                        "Cannot delete the only remaining active Administrator in the system."
                    )
                })
        super().delete(*args, **kwargs)

    def __str__(self):
        """
        Returns string representation showing administrative full name and status.
        """
        return f"{self.full_name} ({self.employment_status})"


# ==============================================================================
# 5. TEACHER PROFILE
# Stores profile data and employment status for teaching staff members.
# ==============================================================================

class Teacher(models.Model):
    """
    Stores comprehensive profile data for teaching staff members.
    """

    class EmploymentStatus(models.TextChoices):
        PROBATION = "Probation", "Probation"
        PERMANENT = "Permanent", "Permanent"
        CONTRACT = "Contract", "Contract"
        RESIGNED = "Resigned", "Resigned"
        TERMINATED = "Terminated", "Terminated"
        RETIRED = "Retired", "Retired"
        ON_LEAVE = "On Leave", "On Leave"

    # One-to-one relationship with the base auth account
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teacher_profile",
        blank=True,
        null=True,
        editable=False,
    )

    # Teacher credentials and personal details
    first_name = models.CharField(max_length=50, validators=[validate_name])
    last_name = models.CharField(max_length=50, validators=[validate_name])
    qualification = models.CharField(max_length=100)
    designation = models.CharField(max_length=100)
    phone = models.CharField(max_length=15, validators=[validate_phone])
    address = models.TextField(null=True, blank=True)
    cnic = models.CharField(max_length=15, unique=True, validators=[validate_cnic])
    gender = models.CharField(
        max_length=10,
        choices=Gender.choices,
        default=Gender.FEMALE,
    )
    employment_status = models.CharField(
        max_length=20,
        choices=EmploymentStatus.choices,
        default=EmploymentStatus.PROBATION,
    )
    joining_date = models.DateField(auto_now_add=True)

    def save(self, *args, **kwargs):
        """
        Ensures consistent title casing for teacher name fields before database save.
        """
        self.first_name = title_case(self.first_name)
        self.last_name = title_case(self.last_name)
        super().save(*args, **kwargs)

    def __str__(self):
        """
        Returns string representation displaying full name and professional designation.
        """
        return f"{self.first_name} {self.last_name} ({self.designation})"


# ==============================================================================
# 6. STUDENT PROFILE
# Stores academic, demographic, and registration records for students.
# ==============================================================================

class Student(models.Model):
    """
    Stores academic and demographic records for enrolled students.
    """

    class RegistrationStatus(models.TextChoices):
        ACTIVE = "Active", "Active"
        LEFT = "Left", "Left"
        GRADUATED = "Graduated", "Graduated"

    # Optional relationship to user auth model
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
        editable=False,
        null=True,
        blank=True,
    )

    # Student identification and guardian contact records
    first_name = models.CharField(max_length=50, validators=[validate_name])
    last_name = models.CharField(max_length=50, validators=[validate_name])
    father_name = models.CharField(max_length=100, validators=[validate_name])
    date_of_birth = models.DateField(validators=[validate_date_of_birth])
    emergency_phone = models.CharField(max_length=15, validators=[validate_phone])
    home_phone = models.CharField(
        max_length=15,
        null=True,
        blank=True,
        validators=[validate_phone],
    )
    address = models.TextField(null=True, blank=True)
    b_form_no = models.CharField(max_length=100, unique=True, validators=[validate_cnic])
    gender = models.CharField(
        max_length=10,
        choices=Gender.choices,
        default=Gender.FEMALE,
    )
    registration_no = models.CharField(
        max_length=60,
        unique=True,
        editable=False,
        blank=True,
    )
    registration_status = models.CharField(
        max_length=20,
        choices=RegistrationStatus.choices,
        default=RegistrationStatus.ACTIVE,
    )

    def save(self, *args, **kwargs):
        """
        Standardizes title casing for student and guardian names upon save.
        """
        self.first_name = title_case(self.first_name)
        self.last_name = title_case(self.last_name)
        self.father_name = title_case(self.father_name)
        super().save(*args, **kwargs)

    def __str__(self):
        """
        Returns string representation displaying student full name and registration identifier.
        """
        return f"{self.first_name} {self.last_name} ({self.registration_no})"