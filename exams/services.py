from django.core.exceptions import ValidationError
from django.db import transaction

from .models import ExamResult


# ==============================================================================
# 1. GRADE CALCULATION SERVICE
# ==============================================================================

def calculate_grade(obtained_marks, total_marks):
    """
    Helper function that computes the percentage 
    and automatically returns the corresponding academic grade.
    """
    # Fallback to failing grade if total marks are missing, zero, or negative
    if total_marks is None or total_marks <= 0:
        return 'F'
        
    # Calculate the percentage achievement from obtained and total marks
    percentage = (float(obtained_marks) / float(total_marks)) * 100
    
    # Evaluate percentage against institutional grading thresholds
    if percentage >= 85:
        return 'A+'
    elif percentage >= 70:
        return 'A'
    elif percentage >= 60:
        return 'B'
    elif percentage >= 50:
        return 'C'
    elif percentage >= 40:
        return 'D'
    else:
        return 'F'


# ==============================================================================
# 2. EXAM RESULT CREATION SERVICE
# ==============================================================================

def create_exam_result(term, enrollment, subject, obtained_marks, total_marks, remarks=None):
    """
    Automatically computes the appropriate grade and saves the exam result to the database. 
    This service is invoked whenever results need to be recorded from views or the administrative panel.
    """
    # 1. Automatically calculate and assign the appropriate letter grade via the service layer
    grade = calculate_grade(obtained_marks, total_marks)
    
    # 2. Instantiate the ExamResult model object with the provided parameters and calculated grade
    result_obj = ExamResult(
        term=term,
        enrollment=enrollment,
        subject=subject,
        obtained_marks=obtained_marks,
        total_marks=total_marks,
        grade=grade,
        remarks=remarks
    )
    
    # 3. Invoke save (the underlying model's full_clean() method will automatically trigger validation checks)
    result_obj.save()
    
    return result_obj


# ==============================================================================
# 3. EXAM MARKS PROCESSING SERVICE
# ==============================================================================

@transaction.atomic
def save_exam_marks(*, term, subject, enrollments, post_data):
    """
    Atomically processes and saves student exam marks, ensuring 
    that editing is strictly blocked if the term is locked or academic year is inactive.
    """
    if not term.academic_year.is_active:
        raise ValidationError("Cannot modify marks for exam terms belonging to an inactive academic year.")

    # Strict Validation: Block modifications if the exam term has been locked after result announcement
    if term.is_locked:
        raise ValidationError("This exam term has been locked. Result has been announced; mark modifications are no longer allowed.")

    total_str = post_data.get('total_marks', '100')
    try:
        total_marks_val = float(total_str)
    except ValueError:
        total_marks_val = 100.0

    for enr in enrollments:
        marks_key = f"marks_{enr.id}"
        status_key = f"status_{enr.id}"
        
        obtained_str = post_data.get(marks_key, "0")
        status_val = post_data.get(status_key, ExamResult.ResultStatus.PRESENT)

        try:
            obtained_val = float(obtained_str)
        except ValueError:
            obtained_val = 0.0

        if status_val == ExamResult.ResultStatus.ABSENT:
            obtained_val = 0.0

        grade = calculate_grade(obtained_val, total_marks_val)
        
        result_obj, created = ExamResult.objects.get_or_create(
            term=term,
            enrollment=enr,
            subject=subject,
            defaults={
                'obtained_marks': obtained_val,
                'total_marks': total_marks_val,
                'grade': grade,
                'result_status': status_val
            }
        )
        if not created:
            result_obj.obtained_marks = obtained_val
            result_obj.total_marks = total_marks_val
            result_obj.grade = grade
            result_obj.result_status = status_val
        
        result_obj.full_clean()
        result_obj.save()