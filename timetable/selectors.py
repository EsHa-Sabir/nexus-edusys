from django.db import models
from django.db.models import Q

from .models import Timetable


# ==============================================================================
# 1. TIMETABLE SELECTOR FUNCTIONS
# ==============================================================================

def get_timetable_for_section(class_section):
    """
    Retrieves all timetable period entries (including both regular subject allocations 
    and elective study groups) associated with a specific class section, optimized 
    with select_related for related entities.
    """
    # Extract primary key identifiers for all subject allocations linked to this class section
    alloc_ids = class_section.subject_allocations.values_list('id', flat=True)
    
    # Query timetable records matching either the section's subject allocations or class-level study groups,
    # optimizing database performance by pre-fetching related subjects, teachers, user profiles, and study groups.
    return Timetable.objects.filter(
        Q(subject_allocation_id__in=alloc_ids) | 
        Q(study_group__class_level=class_section.class_level)
    ).select_related('subject_allocation__subject', 'subject_allocation__teacher__user', 'study_group')
    
    
    
def get_timetable_for_teacher(teacher):
    """
    Retrieves all timetable period entries assigned to a specific teacher
    (either through regular subject allocations or elective study groups).
    """
    if not teacher:
        return Timetable.objects.none()
    
    return Timetable.objects.filter(
        models.Q(subject_allocation__teacher=teacher) | 
        models.Q(study_group__teacher=teacher)
    ).select_related(
        'subject_allocation__subject', 
        'subject_allocation__class_section__class_level', 
        'subject_allocation__class_section__section',
        'study_group__class_level',
        'study_group__subject'
    ).order_by('day', 'period_number')
    
    
    
    
    
from academics.models import Enrollment, StudentGroupMap


def get_timetable_for_student(student):
    """
    Retrieves the active enrollment and weekly timetable slots matching the
    student's class-section subject allocations and mapped elective study groups.
    """
    enrollment = Enrollment.objects.filter(
        student=student,
        academic_year__is_active=True
    ).select_related(
        'class_section__class_level',
        'class_section__section',
        'academic_year'
    ).first()

    if not enrollment or enrollment.enrollment_status != Enrollment.EnrollmentStatus.ACTIVE:
        return enrollment, Timetable.objects.none()

    alloc_ids = enrollment.class_section.subject_allocations.values_list('id', flat=True)
    mapped_group_ids = StudentGroupMap.objects.filter(
        enrollment=enrollment
    ).values_list('study_group_id', flat=True)

    qs = Timetable.objects.filter(
        Q(subject_allocation_id__in=alloc_ids) |
        Q(study_group_id__in=mapped_group_ids)
    ).select_related(
        'subject_allocation__subject',
        'subject_allocation__teacher',
        'study_group__subject',
        'study_group__teacher'
    ).order_by('day', 'period_number')

    return enrollment, qs