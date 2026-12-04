from django.contrib.auth import models
from django.db.models import Count, Q, Sum

from accounts.models import Admin, Student, Teacher
from academics.models import AcademicYear, ClassSection, StudentGroupMap, SubjectAllocation, StudyGroup, Enrollment
from admissions.models import AdmissionRecord
from attendance.models import Attendance
from finance.models import StudentFee, TeacherSalary
from notices.models import Notice, NoticeDistribution
from quiz.models import Quiz


# ==============================================================================
# 1. USER & PROFILE LIST SELECTORS (STUDENT, TEACHER, ADMIN)
# Handles querying, searching, and filtering for student, teacher, and admin profiles[cite: 27].
# ==============================================================================

def get_student_list(search_query=None, status_filter=None, admission_type_filter=None, gender_filter=None):
    """
    Retrieves and filters a queryset of Student records based on search criteria,
    registration status, admission type, and gender, while prefetching admission relations[cite: 27].
    """
    # Initialize base queryset with prefetch optimizations for related admissions data[cite: 27]
    qs = Student.objects.all().prefetch_related('admissions', 'admissions__class_level').order_by('-id')

    # Filter records dynamically if a search query string is supplied[cite: 27]
    if search_query:
        qs = qs.filter(
            Q(first_name__icontains=search_query) | 
            Q(last_name__icontains=search_query) |
            Q(father_name__icontains=search_query) |
            Q(b_form_no__icontains=search_query) |
            Q(registration_no__icontains=search_query)
        )
    
    # Filter queryset by registration status if specified[cite: 27]
    if status_filter:
        qs = qs.filter(registration_status=status_filter)
        
    # Filter queryset by admission type through related admission records, ensuring distinct results[cite: 27]
    if admission_type_filter:
        qs = qs.filter(admissions__admission_type=admission_type_filter).distinct()

    # Filter queryset by gender category using case-insensitive exact matching[cite: 27]
    if gender_filter:
        qs = qs.filter(gender__iexact=gender_filter)
        
    return qs


def get_teacher_list(search_query=None, status_filter=None, gender_filter=None):
    """
    Retrieves and filters a queryset of Teacher profiles based on search terms,
    employment status, and gender attributes using case-insensitive matching[cite: 27].
    """
    # Initialize base queryset ordered by newest records first[cite: 27]
    qs = Teacher.objects.all().order_by('-id')

    # Apply search keyword filters across multiple teacher text fields[cite: 27]
    if search_query:
        qs = qs.filter(
            Q(first_name__icontains=search_query) | 
            Q(last_name__icontains=search_query) |
            Q(cnic__icontains=search_query) |
            Q(phone__icontains=search_query) |
            Q(designation__icontains=search_query)
        )
    
    # Filter records by employment status if parameter is present[cite: 27]
    if status_filter:
        qs = qs.filter(employment_status=status_filter)
        
    # Filter records by gender using case-insensitive exact matching[cite: 27]
    if gender_filter:
        qs = qs.filter(gender__iexact=gender_filter)
        
    return qs


def get_admin_list(search_query=None, status_filter=None):
    """
    Retrieves and filters school administrator profile records with related user information[cite: 27].
    """
    # Fetch admin records optimized with user account relation prefetching[cite: 27]
    qs = Admin.objects.select_related('user').all().order_by('-id')

    # Apply text matching filters for admin name, national identity, or phone contact[cite: 27]
    if search_query:
        qs = qs.filter(
            Q(full_name__icontains=search_query) | 
            Q(cnic__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    # Filter administrative accounts by status if provided[cite: 27]
    if status_filter:
        qs = qs.filter(employment_status=status_filter)
        
    return qs


# ==============================================================================
# 2. ACADEMIC & INSTITUTIONAL STATISTICS SELECTORS
# Computes core counts and metrics for the academic structure[cite: 27].
# ==============================================================================

def get_active_academic_year():
    """
    Fetches and returns the currently active academic year instance[cite: 27].
    """
    return AcademicYear.objects.filter(is_active=True).first()


def get_active_students_count():
    """
    Calculates and returns the total count of currently active students[cite: 27].
    """
    return Student.objects.filter(registration_status=Student.RegistrationStatus.ACTIVE).count()


def get_active_teachers_count():
    """
    Calculates and returns the total count of active teaching staff members,
    excluding those who have resigned, terminated, or retired[cite: 27].
    """
    active_statuses = [
        Teacher.EmploymentStatus.PERMANENT,
        Teacher.EmploymentStatus.PROBATION,
        Teacher.EmploymentStatus.CONTRACT,
        Teacher.EmploymentStatus.ON_LEAVE
    ]
    return Teacher.objects.filter(employment_status__in=active_statuses).count()


def get_total_class_sections_count():
    """
    Returns the total number of class sections configured within the system[cite: 27].
    """
    return ClassSection.objects.count()


# ==============================================================================
# 3. FINANCIAL & TRANSACTIONAL METRICS SELECTORS
# Aggregates fee collection and teacher salary summaries[cite: 27].
# ==============================================================================

def get_fee_collection_stats():
    """
    Aggregates overall fee collection statistics categorized by payment status
    (Paid, Unpaid, Late) alongside the grand total sum[cite: 27].
    """
    stats = StudentFee.objects.aggregate(
        total_paid=Sum('amount', filter=Q(status=StudentFee.FeeStatus.PAID)),
        total_unpaid=Sum('amount', filter=Q(status=StudentFee.FeeStatus.UNPAID)),
        total_late=Sum('amount', filter=Q(status=StudentFee.FeeStatus.LATE)),
        total_amount=Sum('amount')
    )
    
    # Return formatted dictionary handling null aggregates with zero defaults[cite: 27]
    return {
        'total_paid': stats['total_paid'] or 0,
        'total_unpaid': stats['total_unpaid'] or 0,
        'total_late': stats['total_late'] or 0,
        'total_amount': stats['total_amount'] or 0,
    }


def get_teacher_salary_summary():
    """
    Aggregates teacher salary disbursement data separating paid amounts from pending balances[cite: 27].
    """
    return TeacherSalary.objects.aggregate(
        paid_salaries=Sum('amount', filter=Q(status=TeacherSalary.SalaryStatus.PAID)),
        pending_salaries=Sum('amount', filter=Q(status=TeacherSalary.SalaryStatus.PENDING))
    )


# ==============================================================================
# 4. DASHBOARD FEEDS, NOTICES & ANALYTICS SELECTORS
# Fetches feeds, recent admissions, class distributions, and notices[cite: 27].
# ==============================================================================

def get_recent_admissions(limit=5):
    """
    Retrieves a limited list of the most recent student admission records,
    optimized with related student and class level database joins[cite: 27].
    """
    return AdmissionRecord.objects.select_related('student', 'class_level')\
                                 .order_by('-id')[:limit]


def get_class_wise_student_distribution():
    """
    Computes student enrollment distribution across individual classes
    for the current active academic year (useful for chart representations)[cite: 27].
    """
    active_year = get_active_academic_year()
    if not active_year:
        return []

    return ClassSection.objects.values('class_level__class_name')\
        .annotate(total=Count('enrollments', filter=Q(enrollments__academic_year=active_year)))\
        .order_by('class_level__id')


def get_recent_system_notices(limit=4):
    """
    Fetches the latest administrative notice entries ordered by creation timestamp[cite: 27].
    """
    return Notice.objects.select_related('sender').order_by('-created_at')[:limit]


# ==============================================================================
# 5. TEACHER PORTAL & ACADEMIC MANAGEMENT SELECTORS
# Specialized selectors for fetching teacher profiles, managed classes, allocations, and notices[cite: 27].
# ==============================================================================

def get_teacher_profile(user):
    """
    Retrieves the teacher profile associated with a user account[cite: 27].
    """
    return getattr(user, 'teacher_profile', None)


def get_teacher_managed_class(teacher):
    """
    Retrieves the ClassSection if the teacher is the designated class in-charge.
    Note: Each section strictly has only one class teacher[cite: 27].
    """
    if not teacher:
        return None
    return ClassSection.objects.filter(class_teacher=teacher).select_related('class_level', 'section').first()


def get_teacher_regular_allocations(teacher):
    """
    Retrieves regular subjects allocated to the teacher[cite: 27].
    """
    if not teacher:
        return SubjectAllocation.objects.none()
    return SubjectAllocation.objects.filter(teacher=teacher).select_related(
        'subject', 'class_section__class_level', 'class_section__section'
    )


def get_teacher_study_groups(teacher):
    """
    Retrieves elective study groups for 9th and 10th grades taught by the teacher[cite: 27].
    """
    if not teacher:
        return StudyGroup.objects.none()
    return StudyGroup.objects.filter(teacher=teacher).select_related('subject', 'class_level')


def get_class_active_students(class_section, active_year):
    """
    Retrieves active students for a class section based on the fee activation rule[cite: 27].
    """
    if not class_section or not active_year:
        return Enrollment.objects.none()
    
    return Enrollment.objects.filter(
        class_section=class_section,
        academic_year=active_year,
        enrollment_status=Enrollment.EnrollmentStatus.ACTIVE
    ).select_related('student').order_by('roll_no')


def get_teacher_relevant_notices(user):
    """
    Retrieves notices relevant to teachers (overall school and teacher-specific announcements)[cite: 27].
    """
    return Notice.objects.filter(
        distributions__target_type__in=[
            NoticeDistribution.TargetType.ALL,
            NoticeDistribution.TargetType.ALL_TEACHERS
        ]
    ).distinct().order_by('-created_at')[:5]
    
    
    
    
   


def get_student_active_enrollment(student):
    """Returns the student's enrollment for the currently active academic year."""
    if not student:
        return None
    return Enrollment.objects.filter(
        student=student,
        academic_year__is_active=True
    ).select_related(
        'class_section__class_level',
        'class_section__section',
        'academic_year'
    ).first()


def get_student_subjects_and_groups(enrollment):
    """
    Returns regular subject allocations for the student's class-section
    and elective study groups mapped to the student's enrollment.
    """
    if not enrollment or enrollment.enrollment_status != Enrollment.EnrollmentStatus.ACTIVE:
        return SubjectAllocation.objects.none(), StudentGroupMap.objects.none()

    regular_allocations = SubjectAllocation.objects.filter(
        class_section=enrollment.class_section
    ).select_related('subject', 'teacher', 'class_section__class_level', 'class_section__section')

    study_group_maps = StudentGroupMap.objects.filter(
        enrollment=enrollment
    ).select_related('study_group__subject', 'study_group__teacher', 'study_group__class_level')

    return regular_allocations, study_group_maps


def get_student_attendance_summary(enrollment):
    """Returns attendance percentage and counts for an active enrollment."""
    if not enrollment:
        return {'total_days': 0, 'present_days': 0, 'absent_days': 0, 'leave_days': 0, 'percentage': 0}

    records = Attendance.objects.filter(enrollment=enrollment)
    total_days = records.count()
    present_days = records.filter(status=Attendance.AttendanceStatus.PRESENT).count()
    absent_days = records.filter(status=Attendance.AttendanceStatus.ABSENT).count()
    leave_days = records.filter(status=Attendance.AttendanceStatus.LEAVE).count()

    percentage = round((present_days / total_days) * 100, 1) if total_days > 0 else 0
    return {
        'total_days': total_days,
        'present_days': present_days,
        'absent_days': absent_days,
        'leave_days': leave_days,
        'percentage': percentage,
    }


def get_student_available_quizzes_count(enrollment, regular_allocations, study_group_maps):
    """Returns count of quizzes available to the student's section or study groups."""
    if not enrollment or enrollment.enrollment_status != Enrollment.EnrollmentStatus.ACTIVE:
        return 0

    alloc_ids = regular_allocations.values_list('id', flat=True)
    group_ids = study_group_maps.values_list('study_group_id', flat=True)

    return Quiz.objects.filter(
        Q(subject_allocation_id__in=alloc_ids) |
        Q(study_group_id__in=group_ids)
    ).count()