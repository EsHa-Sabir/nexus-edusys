from django.conf import settings
from django.contrib.auth import authenticate, login
from django.db import transaction
from django.db.models import Max

from academics.models import Enrollment
from notices.selectors import get_notices_for_user
from .forms import StudentSelfProfileForm, TeacherProfileForm, UserImageForm
from . import selectors
from .models import Role, Student, User
from .selectors import (
    get_active_academic_year,
    get_teacher_managed_class,
    get_teacher_regular_allocations,
    get_teacher_study_groups,
    get_teacher_relevant_notices,
)

# ==============================================================================
# 1. PROFILE & USER CREATION SERVICES[cite: 28]
# ==============================================================================

def create_profile_with_user(profile_instance, role, password):
    """
    Generates a role-specific sequence identifier and provisions a linked User account
    alongside the incoming profile instance within an atomic database transaction[cite: 28].
    """
    model_class = profile_instance.__class__
    
    # Ensure all database operations execute safely inside an atomic transaction block[cite: 28]
    with transaction.atomic():
        # Retrieve the maximum existing primary key to compute the next incremental sequence number[cite: 28]
        last_id = model_class.objects.aggregate(Max('id'))['id__max']
        seq = (last_id + 1) if last_id else 1
    
        # Extract and sanitize first name, last name, and full name attributes from the profile instance[cite: 28]
        first = getattr(profile_instance, 'first_name', '').strip().lower().replace(" ", "")
        last = getattr(profile_instance, 'last_name', '').strip().lower().replace(" ", "")
        full_name = getattr(profile_instance, 'full_name', '').strip().lower().replace(" ", "")
        
        # Retrieve the configured school domain name from settings with a reliable fallback[cite: 28]
        domain = getattr(settings, 'SCHOOL_DOMAIN', 'nexus.edusys.com')
        
        # Construct a structured, unique, and professional role-specific email format[cite: 28]
        if role == Role.STUDENT:
            # Assign a formatted registration number for student profiles[cite: 28]
            profile_instance.registration_no = f"STD-{seq:04d}"
            # Generated Format Example: std.ali.0001@nexus.eduSys.com[cite: 28]
            email = f"std.{first}.{seq:04d}@{domain}"
        elif role == Role.TEACHER:
            # Generated Format Example: tch.ali.khan.01@nexus.eduSys.com (handles cases with or without last name)[cite: 28]
            email = f"tch.{first}.{last}.{seq:02d}@{domain}" if last else f"tch.{first}.{seq:02d}@{domain}"
        else:
            # Generated Format Example: adm.adminname.0001@nexus.eduSys.com for administrative staff[cite: 28]
            email = f"adm.{full_name}.{seq:02d}@{domain}"
        
        # Instantiate and populate the core authentication user record with the generated email and role[cite: 28]
        new_user = User(
            email=email,
            role=role,
            is_active=True
        )
        new_user.set_password(password)
        new_user.save()
        
        # Establish the OneToOne relationship link between the user account and the profile instance[cite: 28]
        profile_instance.user = new_user
        
        # Re-verify and assign the unique registration format specifically for student model instances[cite: 28]
        if isinstance(profile_instance, Student):
            profile_instance.registration_no = f"STD-{seq:04d}"
            
        # Save the finalized profile instance to the database and return it[cite: 28]
        profile_instance.save()
        return profile_instance


# ==============================================================================
# 2. PROFILE STATUS SYNCHRONIZATION SERVICES[cite: 28]
# ==============================================================================

def update_profile_status(profile_instance, new_status):
    """
    Synchronizes profile status changes against the database record, ensuring
    the associated user's active status automatically aligns with operational states[cite: 28].
    """
    model_class = profile_instance.__class__
    
    with transaction.atomic():
        # Lock the database row during update to verify the pre-existing baseline status[cite: 28]
        db_instance = model_class.objects.select_for_update().get(pk=profile_instance.pk)
        
        # Dynamically determine the correct status field depending on whether the entity is a student or staff[cite: 28]
        status_field = 'registration_status' if isinstance(profile_instance, Student) else 'employment_status'
        current_db_status = getattr(db_instance, status_field)
        
        # Proceed with updates only if the status value has actually changed[cite: 28]
        if current_db_status != new_status:
            setattr(profile_instance, status_field, new_status)
            profile_instance.save()

            # Automatically toggle account activity flags based on operational employment/academic standing[cite: 28]
            if profile_instance.user:
                if isinstance(profile_instance, Student):
                    inactive_statuses = [Student.RegistrationStatus.LEFT, Student.RegistrationStatus.GRADUATED]
                    should_be_active = new_status not in inactive_statuses
                else:
                    inactive_statuses = [
                        profile_instance.EmploymentStatus.RESIGNED, 
                        profile_instance.EmploymentStatus.TERMINATED
                    ]
                    if hasattr(profile_instance.EmploymentStatus, 'RETIRED'):
                        inactive_statuses.append(profile_instance.EmploymentStatus.RETIRED)
                    should_be_active = new_status not in inactive_statuses

                # Update user activity state if it differs from the derived target status[cite: 28]
                if profile_instance.user.is_active != should_be_active:
                    profile_instance.user.is_active = should_be_active
                    profile_instance.user.save(update_fields=['is_active'])
        else:
            # Save standard modifications (e.g., changes to phone number or address) without status alterations[cite: 28]
            profile_instance.save()

    return profile_instance


# ==============================================================================
# 3. AUTHENTICATION & REDIRECT SERVICES[cite: 28]
# ==============================================================================

def authenticate_and_login(request, email, password):
    """
    Authenticates user credentials and signs the user into the session 
    if valid, active, and non-superuser[cite: 28].
    """
    user = authenticate(request, email=email, password=password)
    if user is not None and not user.is_superuser and user.is_active:
        login(request, user)
        return user
    return None


def get_dashboard_redirect_url(user):
    """
    Determines and returns the correct dashboard route URL name 
    based on the authenticated user's role authorization[cite: 28].
    """
    if user.role == Role.ADMIN:
        return 'admin_dashboard'
    elif user.role == Role.TEACHER:
        return 'teacher_dashboard'
    elif user.role == Role.STUDENT:
        return 'student_dashboard'
    
    return 'login'  # Default fallback route for unrecognized roles[cite: 28]


# ==============================================================================
# 4. DASHBOARD CONTEXT COMPILATION SERVICES[cite: 28]
# ==============================================================================

def get_admin_dashboard_context():
    """
    Compiles, aggregates, and formats clean contextual metrics 
    required for rendering the administrative dashboard interface[cite: 28].
    """
    # Fetch high-level institutional statistics using selector functions[cite: 28]
    active_year = selectors.get_active_academic_year()
    students_count = selectors.get_active_students_count()
    teachers_count = selectors.get_active_teachers_count()
    class_sections_count = selectors.get_total_class_sections_count()
    
    fee_stats = selectors.get_fee_collection_stats()
    recent_admissions = selectors.get_recent_admissions(limit=5)
    recent_notices = selectors.get_recent_system_notices(limit=4)
    salary_stats = selectors.get_teacher_salary_summary()

    # Calculate overall fee collection progress percentage[cite: 28]
    total_fee = fee_stats['total_amount']
    paid_fee = fee_stats['total_paid']
    fee_percentage = round((paid_fee / total_fee * 100), 1) if total_fee > 0 else 0

    # Format class-wise distribution datasets specifically for UI charting components (Chart.js)[cite: 28]
    class_distribution = selectors.get_class_wise_student_distribution()
    chart_class_labels = [item['class_level__class_name'] for item in class_distribution]
    chart_class_data = [item['total'] for item in class_distribution]

    # Package collected metrics into a structured context dictionary[cite: 28]
    context = {
        'active_year': active_year,
        'total_students': students_count,
        'total_teachers': teachers_count,
        'total_class_sections': class_sections_count,
        
        # Financial Fee Metrics
        'fee_paid': paid_fee,
        'fee_unpaid': fee_stats['total_unpaid'],
        'fee_late': fee_stats['total_late'],
        'fee_total': total_fee,
        'fee_percentage': fee_percentage,

        # Staff Payroll Metrics
        'salary_paid': salary_stats['paid_salaries'] or 0,
        'salary_pending': salary_stats['pending_salaries'] or 0,

        # Recent Feed Entries
        'recent_admissions': recent_admissions,
        'recent_notices': recent_notices,

        # Chart Data Bindings
        'chart_class_labels': chart_class_labels,
        'chart_class_data': chart_class_data,
        'chart_fee_data': [
            float(fee_stats['total_paid']), 
            float(fee_stats['total_unpaid']), 
            float(fee_stats['total_late'])
        ],
    }
    
    return context


def get_teacher_dashboard_context(teacher):
    """
    Prepares and compiles the complete context data required for rendering the teacher dashboard[cite: 28].
    """
    active_year = get_active_academic_year()
    class_incharge = get_teacher_managed_class(teacher)
    regular_allocations = get_teacher_regular_allocations(teacher)
    study_groups = get_teacher_study_groups(teacher)
    recent_notices = get_teacher_relevant_notices(teacher.user if teacher else None)

    total_assigned = regular_allocations.count() + study_groups.count()

    return {
        'active_year': active_year,
        'class_incharge': class_incharge,
        'regular_allocations': regular_allocations,
        'study_groups': study_groups,
        'total_assigned_subjects': total_assigned,
        'recent_notices': recent_notices,
    }


def update_teacher_profile_service(user, teacher, post_data, files_data):
    """
    Validates and updates the teacher profile records alongside user profile image media[cite: 28].
    """
    user_form = UserImageForm(post_data, files_data, instance=user)
    teacher_form = TeacherProfileForm(post_data, instance=teacher)
    
    if user_form.is_valid() and teacher_form.is_valid():
        user_form.save()
        teacher_form.save()
        return True, "Profile updated successfully!"
    else:
        return False, "Please correct the errors in the form."


def remove_teacher_profile_image_service(user):
    """
    Removes the user profile picture from storage media (disk file deletion is handled via custom signals)[cite: 28].
    """
    if user.profile_image:
        user.profile_image.delete(save=True)
        return True, "Profile picture removed successfully."
    return False, "No profile picture to remove."




def update_student_profile_service(user, student, post_data, files_data):
    """
    Validates and updates the student's permitted contact details alongside user profile image media.
    """
    user_form = UserImageForm(post_data, files_data, instance=user)
    student_form = StudentSelfProfileForm(post_data, instance=student)
    
    if user_form.is_valid() and student_form.is_valid():
        user_form.save()
        student_form.save()
        return True, "Profile updated successfully!"
    else:
        return False, "Please correct the errors in the form."


def remove_student_profile_image_service(user):
    """
    Removes the student's profile picture from storage media.
    """
    if user.profile_image:
        user.profile_image.delete(save=True)
        return True, "Profile picture removed successfully."
    return False, "No profile picture to remove."




def get_student_dashboard_context(student):
    """
    Compiles context data for the student dashboard, including enrollment,
    subjects, study groups, attendance summary, quizzes count, and notices.
    """
    active_year = selectors.get_active_academic_year()
    enrollment = selectors.get_student_active_enrollment(student)
    is_active_enrollment = bool(enrollment and enrollment.enrollment_status == Enrollment.EnrollmentStatus.ACTIVE)

    regular_allocations, study_group_maps = selectors.get_student_subjects_and_groups(enrollment)
    attendance_summary = selectors.get_student_attendance_summary(enrollment) if is_active_enrollment else {
        'total_days': 0, 'present_days': 0, 'absent_days': 0, 'leave_days': 0, 'percentage': 0
    }
    quizzes_count = selectors.get_student_available_quizzes_count(
        enrollment, regular_allocations, study_group_maps
    ) if is_active_enrollment else 0

    recent_notices = get_notices_for_user(student.user)[:5] if student and student.user else []
    total_subjects = regular_allocations.count() + study_group_maps.count()

    return {
        'student': student,
        'active_year': active_year,
        'enrollment': enrollment,
        'is_active_enrollment': is_active_enrollment,
        'regular_allocations': regular_allocations,
        'study_group_maps': study_group_maps,
        'total_subjects': total_subjects,
        'attendance_summary': attendance_summary,
        'quizzes_count': quizzes_count,
        'recent_notices': recent_notices,
    }