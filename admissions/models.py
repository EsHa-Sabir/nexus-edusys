from django.db import models
from django.utils import timezone

from .validators import validate_admission_date, validate_positive_fee


# ==============================================================================
# 1. ADMISSION RECORD MODEL
# ==============================================================================

class AdmissionRecord(models.Model):
    """
    Represents an official admission or re-admission record for a student 
    within a specific academic class, tracking fees, dates, and administrative details.
    """
    
    class AdmissionType(models.TextChoices):
        NEW = 'New', 'New'
        TRANSFER = 'Transfer', 'Transfer'
        RE_ADMISSION = 'Re-Admission', 'Re-Admission'
        MIGRATION = 'Migration', 'Migration'

    # Foreign key relationship linking to the Student model in the 'accounts' app
    student = models.ForeignKey(
        'accounts.Student', 
        on_delete=models.CASCADE, 
        related_name='admissions'
    )
    
    # Foreign key relationship linking to the Class model in the 'academics' app
    class_level = models.ForeignKey(
        'academics.Class', 
        on_delete=models.SET_NULL, 
        null=True,
        related_name='admissions'
    )
    
    # The official date when the admission process took place
    admission_date = models.DateField(
        validators=[validate_admission_date],
        default=timezone.now
    )
    
    # Auto-generated unique tracking number for the admission, marked as non-editable
    admission_no = models.CharField(
        max_length=50, 
        unique=True, 
        blank=True, 
        editable=False
    )
    
    # The monetary fee charged for processing the admission
    admission_fee = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[validate_positive_fee]
    )
    
    # Specifies the classification or entry path type of the admission
    admission_type = models.CharField(
        max_length=20, 
        choices=AdmissionType.choices, 
        default=AdmissionType.NEW
    )
   
    # Optional text field for administrative notes or remarks
    remarks = models.TextField(null=True, blank=True)
    
    class Meta:
        # Database-level constraints to ensure a student cannot have multiple admissions on the same date
        constraints = [
            models.UniqueConstraint(
                fields=["student", "admission_date"], 
                name="unique_student_admission"
            ),
        ]
    
    def __str__(self):
        """
        Returns a readable string representation displaying the student's name and class.
        """
        class_name = self.class_level.class_name if self.class_level else 'N/A'
        return f"Admission: {self.student.first_name} in {class_name}"