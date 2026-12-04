from django.db import models
from django.utils import timezone
from django.core.exceptions import ValidationError


# =====================================================================
# SECTION A: STUDENT ATTENDANCE INFRASTRUCTURE
# Manages daily student attendance tracking strictly adhering to ERD specifications.
# =====================================================================

class Attendance(models.Model):
    """
    Stores daily attendance records (Present, Absent, Leave) for enrolled students 
    linked to specific academic sessions and dates.
    """
    
    class AttendanceStatus(models.TextChoices):
        PRESENT = 'Present', 'Present'
        ABSENT = 'Absent', 'Absent'
        LEAVE = 'Leave', 'Leave'

    # Reference to student enrollment record in the academics app
    enrollment = models.ForeignKey(
        'academics.Enrollment', 
        on_delete=models.CASCADE, 
        related_name='attendances'
    )
    
    # Specific calendar date for the attendance record
    date = models.DateField()
    
    # Attendance status enumeration field
    status = models.CharField(
        max_length=20, 
        choices=AttendanceStatus.choices, 
        default=AttendanceStatus.PRESENT
    )

    def clean(self):
        super().clean()

        # 1. Future Date Check: Prevent recording attendance for upcoming dates
        if self.date and self.date > timezone.now().date():
            raise ValidationError({
                'date': "Attendance cannot be marked for a future date."
            })

        # 2. Active Enrollment Check: Ensure the student enrollment is currently active
        if self.enrollment:
            if self.enrollment.enrollment_status != 'Active':
                raise ValidationError({
                    'enrollment': f"This student's enrollment is not active (Status: {self.enrollment.get_enrollment_status_display()}). Attendance can only be marked for active students."
                })

            # 3. Active Academic Year Check: Ensure enrollment belongs to the current active academic year
            if hasattr(self.enrollment, 'academic_year') and not self.enrollment.academic_year.is_active:
                raise ValidationError({
                    'enrollment': "This enrollment does not belong to the active academic year."
                })

    def save(self, *args, **kwargs):
        # Enforce validation checks before saving to the database
        self.full_clean()
        super().save(*args, **kwargs)

    class Meta:
        # Database constraint: Ensures unique attendance record per student enrollment and date
        constraints = [
            models.UniqueConstraint(
                fields=['enrollment', 'date'], 
                name='unique_enrollment_date_attendance'
            )
        ]

    def __str__(self):
        return f"{self.enrollment.student} | {self.date} | {self.status}"