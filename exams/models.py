from django.core.exceptions import ValidationError
from django.db import models

from academics.models import StudentGroupMap


# ==============================================================================
# 1. EXAM TERM MODEL
# ==============================================================================

class ExamTerm(models.Model):
    """
    Represents an examination term (e.g., Mid Term, Final Term) 
    associated with a specific academic year.
    """
    
    class TermType(models.TextChoices):
        FIRST_TERM = 'First Term', 'First Term'
        SECOND_TERM = 'Second Term', 'Second Term'
        FINAL_TERM = 'Final Term', 'Final Term'

    # The designation or name of the examination term
    term_name = models.CharField(
        max_length=100, 
        choices=TermType.choices, 
        default=TermType.FIRST_TERM
    )
    
    # Foreign key referencing the academic year in the 'academics' app
    academic_year = models.ForeignKey(
        'academics.AcademicYear', 
        on_delete=models.PROTECT
    )
    
    # Term lock status controlled by admin after result announcement
    is_locked = models.BooleanField(
        default=False,
        help_text="Check this to lock marks entry and prevent teacher edits after result announcement."
    )

    class Meta:
        # Ensures that an exam term name cannot be duplicated within the same academic year
        constraints = [
            models.UniqueConstraint(
                fields=['term_name', 'academic_year'], 
                name='unique_exam_term'
            )
        ]

    def __str__(self):
        """
        Returns a formatted string representation of the exam term and academic year.
        """
        return f"{self.term_name} ({self.academic_year})"


# ==============================================================================
# 2. EXAM RESULT MODEL
# ==============================================================================

class ExamResult(models.Model):
    """
    Tracks individual student academic performance, marks obtained, 
    grades, and attendance status for a specific subject in a given exam term.
    """

    class ResultStatus(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"

    # Foreign key relationship linking to the ExamTerm model
    term = models.ForeignKey(
        ExamTerm,
        on_delete=models.CASCADE,
        related_name="results",
    )

    # Foreign key relationship linking to the Enrollment model in the 'academics' app
    enrollment = models.ForeignKey(
        "academics.Enrollment",
        on_delete=models.CASCADE,
        related_name="exam_results",
    )

    # Foreign key relationship linking to the Subject model in the 'academics' app
    subject = models.ForeignKey(
        "academics.Subject",
        on_delete=models.CASCADE,
        related_name="exam_results",
    )

    # Tracks whether the student attended the exam or was absent
    result_status = models.CharField(
        max_length=20,
        choices=ResultStatus.choices,
        default=ResultStatus.PRESENT,
    )

    # Marks achieved by the student in the examination
    obtained_marks = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
    )

    # Maximum possible marks for the exam subject
    total_marks = models.DecimalField(
        max_digits=5,
        decimal_places=2,
    )

    # Alphabetical or performance grade assigned (optional)
    grade = models.CharField(
        max_length=5,
        blank=True,
        null=True,
    )

    # Optional remarks or performance feedback notes
    remarks = models.CharField(
        max_length=255,
        null=True,
        blank=True,
    )

    def clean(self):
        """
        Performs comprehensive model validation to ensure data integrity 
        regarding marks ranges, attendance rules, academic year matching, and valid subject allocations.
        """
        super().clean()

        # Validates that obtained marks cannot be negative values
        if (
            self.obtained_marks is not None
            and self.obtained_marks < 0
        ):
            raise ValidationError({
                "obtained_marks": "Obtained marks cannot be negative."
            })

        # Validates that total marks cannot be zero or negative
        if (
            self.total_marks is not None
            and self.total_marks <= 0
        ):
            raise ValidationError({
                "total_marks": "Total marks cannot be zero or negative."
            })

        # Validates that obtained marks do not exceed the total marks limit
        if (
            self.obtained_marks is not None
            and self.total_marks is not None
            and self.obtained_marks > self.total_marks
        ):
            raise ValidationError({
                "obtained_marks": "Obtained marks cannot exceed total marks."
            })

        # Enforces that an absent student must have zero obtained marks
        if self.result_status == self.ResultStatus.ABSENT:
            if self.obtained_marks != 0:
                raise ValidationError({
                    "obtained_marks": "Obtained marks for an absent student must be 0."
                })

        # Validates that the academic year of the exam term matches the student's enrollment academic year
        if self.term and self.enrollment:
            if self.term.academic_year != self.enrollment.academic_year:
                raise ValidationError({
                    "term": "The academic year of the exam term does not match the student's enrollment academic year."
                })
                
        # Validates that the subject is valid and authorized for the student
        if self.enrollment and self.subject:
            student_class = self.enrollment.class_section
            
            # Check 1: Verify normal subject allocation at the class-section level using 'subject_allocations'
            is_normal_subject = self.subject.subject_allocations.filter(class_section=student_class).exists()
            
            # Check 2: Verify elective group subject allocation via StudentGroupMap
            is_group_subject = StudentGroupMap.objects.filter(
                enrollment=self.enrollment,
                study_group__subject=self.subject
            ).exists()

            if not (is_normal_subject or is_group_subject):
                raise ValidationError({
                    "subject": f"The subject ({self.subject.subject_name}) is not assigned to this student's class ({student_class})."
                })

    def save(self, *args, **kwargs):
        """
        Triggers full model validation checks automatically prior to saving the record.
        """
        self.full_clean()
        super().save(*args, **kwargs)

    class Meta:
        # Database constraint to prevent duplicate result entries for the same student, term, and subject combination
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "term",
                    "enrollment",
                    "subject",
                ],
                name="unique_student_subject_result",
            )
        ]

    def __str__(self):
        """
        Returns a readable string summary featuring student name, subject, and grade.
        """
        return (
            f"{self.enrollment.student.first_name} | "
            f"{self.subject.subject_name} | "
            f"{self.grade}"
        )