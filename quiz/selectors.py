from django.utils.timezone import now as get_current_time

from academics.models import Enrollment, StudentGroupMap

from .models import Quiz, StudentQuizAttempt
from django.db import models

def get_teacher_quizzes(teacher_profile):
    """Teacher ki assigned class sections aur study groups ke mutabiq quizzes fetch karta hai."""
    assigned_sections = teacher_profile.subject_allocations.values_list('class_section', flat=True)
    return Quiz.objects.filter(
        models.Q(subject_allocation__class_section__in=assigned_sections) |
        models.Q(study_group__teacher=teacher_profile)
    ).distinct().order_by('-start_time')

def get_quiz_attempts(quiz_id):
    """Kisi specific quiz ke liye sabhi students ke attempts fetch karta hai."""
    return StudentQuizAttempt.objects.filter(quiz_id=quiz_id).select_related('enrollment__student')





def get_student_active_enrollment(student):
    """Returns the student's active enrollment for the active academic year."""
    return Enrollment.objects.filter(
        student=student,
        academic_year__is_active=True
    ).select_related(
        'class_section__class_level',
        'class_section__section',
        'academic_year'
    ).first()


def get_student_quizzes_with_status(student):
    """
    Returns active enrollment and a list of dicts containing each eligible quiz
    (matching class subject allocations or mapped study groups), its time status
    ('upcoming', 'open', 'closed'), and the student's attempt if any.
    """
    enrollment = get_student_active_enrollment(student)
    if not enrollment or enrollment.enrollment_status != Enrollment.EnrollmentStatus.ACTIVE:
        return enrollment, []

    alloc_ids = enrollment.class_section.subject_allocations.values_list('id', flat=True)
    mapped_group_ids = StudentGroupMap.objects.filter(
        enrollment=enrollment
    ).values_list('study_group_id', flat=True)

    quizzes = Quiz.objects.filter(
        models.Q(subject_allocation_id__in=alloc_ids) |
        models.Q(study_group_id__in=mapped_group_ids)
    ).select_related(
        'subject_allocation__subject',
        'subject_allocation__teacher',
        'subject_allocation__class_section__class_level',
        'subject_allocation__class_section__section',
        'study_group__subject',
        'study_group__teacher',
        'study_group__class_level'
    ).prefetch_related('questions').distinct().order_by('-start_time')

    attempts_map = {
        att.quiz_id: att
        for att in StudentQuizAttempt.objects.filter(enrollment=enrollment, quiz__in=quizzes)
    }

    current_dt = get_current_time()
    items = []
    for quiz in quizzes:
        if current_dt < quiz.start_time:
            window_status = 'upcoming'
        elif current_dt <= quiz.end_time:
            window_status = 'open'
        else:
            window_status = 'closed'

        attempt = attempts_map.get(quiz.id)
        items.append({
            'quiz': quiz,
            'attempt': attempt,
            'window_status': window_status,
            'can_attempt': (window_status == 'open') and not (attempt and attempt.is_submitted),
        })

    return enrollment, items