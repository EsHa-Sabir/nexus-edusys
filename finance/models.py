from django.db import models


# ==============================================================================
# 1. GLOBAL ENUMERATIONS & CHOICES
# ==============================================================================

class MonthChoices(models.TextChoices):
    """
    Standard calendar month choices used across financial and academic modules 
    for tracking monthly fees, salaries, and recurring schedules.
    """
    JANUARY = "January", "January"
    FEBRUARY = "February", "February"
    MARCH = "March", "March"
    APRIL = "April", "April"
    MAY = "May", "May"
    JUNE = "June", "June"
    JULY = "July", "July"
    AUGUST = "August", "August"
    SEPTEMBER = "September", "September"
    OCTOBER = "October", "October"
    NOVEMBER = "November", "November"
    DECEMBER = "December", "December"


# ==============================================================================
# 2. STUDENT FEE MODEL
# ==============================================================================

class StudentFee(models.Model):
    """
    Represents individual student tuition and fee payment records linked 
    to a specific academic enrollment and calendar month.
    """
    
    # Enumeration for tracking the payment status of a student fee record
    class FeeStatus(models.TextChoices):
        PAID = 'Paid', 'Paid'
        UNPAID = 'Unpaid', 'Unpaid'
        LATE = 'Late', 'Late'

    # Foreign key linking the fee record to a specific student enrollment profile
    enrollment = models.ForeignKey(
        "academics.Enrollment",
        on_delete=models.CASCADE,
        related_name="fees"
    )

    # Monetary amount assigned or paid for the fee term
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # Target calendar month for which the fee is applicable
    fee_month = models.CharField(
        max_length=20,
        choices=MonthChoices.choices
    )
    
    # Current settlement status of the fee (defaults to Unpaid)
    status = models.CharField(
        max_length=20, 
        choices=FeeStatus.choices, 
        default=FeeStatus.UNPAID
    )

    # Deadline date by which the fee payment is expected
    due_date = models.DateField()

    # Actual timestamp/date when the payment was successfully processed
    payment_date = models.DateField(
        null=True,
        blank=True
    )

    class Meta:
        # Ensure a student enrollment cannot have duplicate fee entries for the same month
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment", "fee_month"],
                name="unique_student_fee_month"
            )
        ]
        verbose_name_plural = 'Student Fees'

    def __str__(self):
        """String representation showing student enrollment and target fee month."""
        return f"{self.enrollment} - {self.fee_month}"


# ==============================================================================
# 3. TEACHER SALARY MODEL
# ==============================================================================

class TeacherSalary(models.Model):
    """
    Represents monthly payroll and salary disbursement records 
    associated with faculty members and instructors.
    """

    # Enumeration for tracking the disbursement status of a teacher salary record
    class SalaryStatus(models.TextChoices):
        PENDING = "Pending", "Pending"
        PAID = "Paid", "Paid"

    # Foreign key linking the salary record to a specific teacher profile
    teacher = models.ForeignKey(
        "accounts.Teacher",
        on_delete=models.CASCADE,
        related_name="salaries"
    )

    # Monetary compensation amount allocated or disbursed
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    # Target calendar month for the salary payroll period
    salary_month = models.CharField(
        max_length=20,
        choices=MonthChoices.choices
    )

    # Current clearance status of the salary payment (defaults to Pending)
    status = models.CharField(
        max_length=20,
        choices=SalaryStatus.choices,
        default=SalaryStatus.PENDING
    )

    # Actual date when the salary was disbursed to the teacher
    payment_date = models.DateField(
        null=True,
        blank=True
    )

    class Meta:
        # Ensure a teacher cannot have duplicate salary records for the same month
        constraints = [
            models.UniqueConstraint(
                fields=["teacher", "salary_month"],
                name="unique_teacher_salary_month"
            )
        ]
        verbose_name_plural = 'Teacher Salaries'

    def __str__(self):
        """String representation showing teacher name and target salary month."""
        return f"{self.teacher} - {self.salary_month}"