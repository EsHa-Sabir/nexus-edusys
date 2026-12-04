from django.db.models import Q
from .models import Notice, NoticeDistribution


# ==============================================================================
# SECTION 1: ADMINISTRATIVE & GENERAL NOTICE SELECTORS
# ==============================================================================

def get_all_notices_for_admin():
    """
    Retrieves all sent notices for administrative oversight, optimized with
    prefetch_related for distribution targets and select_related for senders.
    """
    return Notice.objects.prefetch_related('distributions').select_related('sender').order_by('-created_at')


def get_notice_by_id(notice_id):
    """
    Retrieves and returns a single notice instance matching the specified primary key identifier,
    or None if the notice does not exist.
    """
    return Notice.objects.filter(id=notice_id).first()


# ==============================================================================
# SECTION 2: ROLE-BASED TARGETED NOTICE SELECTOR
# ==============================================================================

def get_notices_for_user(user):
    """
    Dynamically filters and retrieves relevant notices for a given user (Student or Teacher)
    based on their profile, role, class enrollments, and specific distribution target rules.
    """
    # Grant full access to superusers and administrators
    if user.is_superuser or getattr(user, 'role', '') == 'ADMIN':
        return Notice.objects.all().order_by('-created_at')

    # Initialize a set to accumulate unique notice primary keys matching user criteria
    notice_ids = set()

    # 1. Broad / Global Targets (Notices broadcasted to the overall school)
    global_dists = NoticeDistribution.objects.filter(target_type='ALL')
    notice_ids.update(global_dists.values_list('notice_id', flat=True))

    # 2. Teacher-Specific Matching & Responsibilities
    if hasattr(user, 'teacher_profile'):
        teacher = user.teacher_profile

        # Filter notices targeted at all teachers or specifically to this teacher profile
        teacher_dists = NoticeDistribution.objects.filter(
            Q(target_type='ALL_TEACHERS') |
            Q(target_type='TEACHER', target_id=teacher.id)
        )
        notice_ids.update(teacher_dists.values_list('notice_id', flat=True))

        # Retrieve section IDs and class IDs assigned to the teacher
        assigned_section_ids = teacher.class_sections.values_list('id', flat=True)
        assigned_class_ids = teacher.class_sections.values_list('class_level_id', flat=True)

        # Filter notices targeted at class teachers or class-level teacher groups
        class_teacher_dists = NoticeDistribution.objects.filter(
            Q(target_type='CLASS_TEACHER_ONLY', target_id__in=assigned_section_ids) |
            Q(target_type='CLASS_TEACHERS', target_id__in=assigned_class_ids)
        )
        notice_ids.update(class_teacher_dists.values_list('notice_id', flat=True))

    # 3. Student-Specific Matching & Active Enrollments
    if hasattr(user, 'student_profile'):
        student = user.student_profile
        active_enrollment = student.enrollments.filter(academic_year__is_active=True).first()

        # Filter notices targeted at all students or specifically to this student profile
        student_dists = NoticeDistribution.objects.filter(
            Q(target_type='ALL_STUDENTS') |
            Q(target_type='STUDENT', target_id=student.id)
        )
        notice_ids.update(student_dists.values_list('notice_id', flat=True))

        # Include class-wide and section-wide notices if the student has an active enrollment
        if active_enrollment:
            sec_id = active_enrollment.class_section_id
            cls_id = active_enrollment.class_section.class_level_id

            class_dists = NoticeDistribution.objects.filter(
                Q(target_type='CLASS', target_id=cls_id) |
                Q(target_type='CLASS_SECTION', target_id=sec_id)
            )
            notice_ids.update(class_dists.values_list('notice_id', flat=True))

    # Return final queryset of distinct notices matched for the user, ordered by creation date descending
    return Notice.objects.filter(id__in=notice_ids).order_by('-created_at')


# ==============================================================================
# SECTION 3: TEACHER SENT NOTICES SELECTOR
# ==============================================================================

def get_notices_sent_by_teacher(teacher_user):
    """
    Retrieves all notices sent by a specific teacher user.
    """
    return Notice.objects.filter(sender=teacher_user).prefetch_related('distributions').order_by('-created_at')