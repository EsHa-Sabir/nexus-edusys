from academics.models import Enrollment
from attendance.models import Attendance


# ==============================================================================
# ATTENDANCE SELECTOR FUNCTIONS
# Query functions to fetch attendance data and teacher section assignments.
# ==============================================================================

def get_class_teacher_section(teacher):
    """
    Checks whether the teacher is designated as a class teacher or in-charge 
    for a section.
    """
    if not teacher:
        return None
    return getattr(teacher, 'managed_section', None)


def get_attendance_for_date(class_section, date, active_year):
    """
    Retrieves a queryset of attendance records for a specific class section, 
    date, and active academic year, optimized with select_related.
    """
    return Attendance.objects.filter(
        enrollment__class_section=class_section,
        enrollment__academic_year=active_year,
        date=date
    ).select_related('enrollment__student')
    
    
    
    
    
    
    
    
def get_student_attendance_history(student, month=None, status_filter=None):
    """
    Retrieves the active enrollment, attendance summary counts/percentage,
    and filtered daily attendance records for a given student.
    """
    enrollment = Enrollment.objects.filter(
        student=student,
        academic_year__is_active=True
    ).select_related(
        'class_section__class_level',
        'class_section__section',
        'academic_year'
    ).first()

    empty_summary = {
        'total_days': 0,
        'present_days': 0,
        'absent_days': 0,
        'leave_days': 0,
        'percentage': 0,
    }

    if not enrollment:
        return None, empty_summary, Attendance.objects.none()

    all_records = Attendance.objects.filter(enrollment=enrollment).order_by('-date')
    total_days = all_records.count()
    present_days = all_records.filter(status=Attendance.AttendanceStatus.PRESENT).count()
    absent_days = all_records.filter(status=Attendance.AttendanceStatus.ABSENT).count()
    leave_days = all_records.filter(status=Attendance.AttendanceStatus.LEAVE).count()
    percentage = round((present_days / total_days) * 100, 1) if total_days > 0 else 0

    summary = {
        'total_days': total_days,
        'present_days': present_days,
        'absent_days': absent_days,
        'leave_days': leave_days,
        'percentage': percentage,
    }

    filtered_records = all_records
    if month:
        try:
            filtered_records = filtered_records.filter(date__month=int(month))
        except (ValueError, TypeError):
            pass
    if status_filter:
        filtered_records = filtered_records.filter(status=status_filter)

    return enrollment, summary, filtered_records