from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import StudentFee, TeacherSalary
from . import selectors


# ==============================================================================
# 1. STUDENT FEE BUSINESS LOGIC & SERVICES
# ==============================================================================

def bulk_delete_fees(fee_ids: list):
    """
    Deletes multiple student fee records in bulk based on a provided list of primary keys.
    """
    StudentFee.objects.filter(id__in=fee_ids).delete()


def delete_fee(fee_id: int):
    """
    Deletes a single student fee record identified by its primary key.
    """
    fee = selectors.get_fee_by_id(fee_id)
    fee.delete()


def mark_fee_as_paid(fee_id: int) -> StudentFee:
    """
    Updates a student fee record's status to Paid and records the current payment date.
    Raises a ValidationError if the fee has already been paid.
    """
    fee = selectors.get_fee_by_id(fee_id)
    if fee.status == StudentFee.FeeStatus.PAID:
        raise ValidationError("This fee has already been paid.")
    
    fee.status = StudentFee.FeeStatus.PAID
    fee.payment_date = timezone.now().date()
    fee.save(update_fields=['status', 'payment_date'])
    return fee


# ==============================================================================
# 2. TEACHER SALARY BUSINESS LOGIC & SERVICES
# ==============================================================================

def bulk_delete_salaries(salary_ids: list):
    """
    Deletes multiple teacher salary payroll records in bulk based on a provided list of primary keys.
    """
    TeacherSalary.objects.filter(id__in=salary_ids).delete()


def delete_salary(salary_id: int):
    """
    Deletes a single teacher salary record identified by its primary key.
    """
    salary = selectors.get_salary_by_id(salary_id)
    salary.delete()


def mark_salary_as_paid(salary_id: int) -> TeacherSalary:
    """
    Updates a teacher salary record's status to Paid and records the current payment date.
    Raises a ValidationError if the salary has already been paid.
    """
    salary = selectors.get_salary_by_id(salary_id)
    if salary.status == TeacherSalary.SalaryStatus.PAID:
        raise ValidationError("This salary has already been paid.")
    
    salary.status = TeacherSalary.SalaryStatus.PAID
    salary.payment_date = timezone.now().date()
    salary.save(update_fields=['status', 'payment_date'])
    return salary