from academics.models import Enrollment
from .models import Attendance


# ==============================================================================
# ATTENDANCE SERVICE FUNCTIONS
# Service functions to handle saving and updating student attendance records.
# ==============================================================================

def save_class_attendance(class_section, date, attendance_data, active_year):
    """
    Saves or updates student attendance records in the database via their active enrollment 
    for a specified class section, date, and academic year.
    """
    for student_id, status in attendance_data.items():
        # Retrieve the active student enrollment for the given class section and academic year
        enrollment = Enrollment.objects.filter(
            class_section=class_section,
            student_id=student_id,
            academic_year=active_year,
            enrollment_status=Enrollment.EnrollmentStatus.ACTIVE
        ).first()

        if enrollment:
            # Create or update the attendance record for the student enrollment and date
            Attendance.objects.update_or_create(
                enrollment=enrollment,
                date=date,
                defaults={
                    'status': status,
                }
            )