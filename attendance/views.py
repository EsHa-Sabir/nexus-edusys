from django.contrib import messages
from django.shortcuts import redirect, render
from django.utils import timezone

from academics.models import Enrollment
from accounts.decorators import role_required
from accounts.models import Role
from accounts.selectors import get_active_academic_year, get_teacher_managed_class
from attendance.models import Attendance

from .selectors import get_attendance_for_date
from .services import save_class_attendance


# ==============================================================================
# SECTION 1: TEACHER DAILY ATTENDANCE MANAGEMENT
# Handles marking and editing student attendance for designated class teachers[cite: 12].
# ==============================================================================

@role_required(allowed_roles=[Role.TEACHER])
def mark_daily_attendance(request):
    """
    Handles marking and editing daily attendance for class teachers[cite: 12].
    """
    teacher = getattr(request.user, 'teacher_profile', None)  #[cite: 12]
    class_incharge = get_teacher_managed_class(teacher)  #[cite: 12]
    active_year = get_active_academic_year()  #[cite: 12]

    if not class_incharge:
        messages.error(request, "You are not designated as a class teacher for any class, therefore you cannot mark attendance.")  #[cite: 12]
        return redirect('teacher_dashboard')  #[cite: 12]

    selected_date = request.GET.get('date', timezone.now().date().isoformat())  #[cite: 12]

    active_students = Enrollment.objects.filter(
        class_section=class_incharge,
        academic_year=active_year,
        enrollment_status=Enrollment.EnrollmentStatus.ACTIVE
    ).select_related('student').order_by('roll_no')  #[cite: 12]

    # Map existing attendance records from student_id to status[cite: 12]
    existing_attendance = {
        att.enrollment.student_id: att.status for att in get_attendance_for_date(class_incharge, selected_date, active_year)
    }  #[cite: 12]

    if request.method == 'POST':
        date_str = request.POST.get('attendance_date')  #[cite: 12]
        attendance_payload = {}  #[cite: 12]
        for key, value in request.POST.items():
            if key.startswith('status_'):
                student_id = key.split('_')[1]
                attendance_payload[student_id] = value  #[cite: 12]

        save_class_attendance(class_incharge, date_str, attendance_payload, active_year)  #[cite: 12]
        messages.success(request, f"Attendance for {date_str} successfully saved!")  #[cite: 12]
        return redirect(f"{request.path}?date={date_str}")  #[cite: 12]

    context = {
        'class_incharge': class_incharge,
        'active_students': active_students,
        'selected_date': selected_date,
        'existing_attendance': existing_attendance,
        'active_year': active_year,
    }  #[cite: 12]
    return render(request, 'teachers/mark_attendance.html', context) 





from django.shortcuts import get_object_or_404
from accounts.models import Student
from .selectors import get_attendance_for_date, get_student_attendance_history


@role_required(allowed_roles=[Role.STUDENT])
def student_attendance_view(request):
    """
    Displays the logged-in student's attendance summary and daily attendance history
    with optional month and status filters.
    """
    student = get_object_or_404(Student, user=request.user)
    selected_month = request.GET.get('month', '')
    selected_status = request.GET.get('status', '')

    enrollment, summary, records = get_student_attendance_history(
        student,
        month=selected_month or None,
        status_filter=selected_status or None,
    )
    is_active_enrollment = bool(enrollment and enrollment.enrollment_status == Enrollment.EnrollmentStatus.ACTIVE)

    months = [
        ('1', 'January'), ('2', 'February'), ('3', 'March'), ('4', 'April'),
        ('5', 'May'), ('6', 'June'), ('7', 'July'), ('8', 'August'),
        ('9', 'September'), ('10', 'October'), ('11', 'November'), ('12', 'December'),
    ]

    context = {
        'student': student,
        'enrollment': enrollment,
        'is_active_enrollment': is_active_enrollment,
        'summary': summary,
        'records': records,
        'months': months,
        'selected_month': selected_month,
        'selected_status': selected_status,
        'status_choices': Attendance.AttendanceStatus.choices,
    }
    return render(request, 'students/student_attendance.html', context)