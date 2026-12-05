from collections import defaultdict

from academics.models import Enrollment, SubjectAllocation
from exams.models import ExamResult
from exams.services import calculate_grade
from .models import ExamTerm


# ==============================================================================
# SECTION 1: ADMIN CLASS REPORT SELECTORS
# ==============================================================================

def get_class_term_results_for_admin(class_section_id, term_id) -> list:
    """
    Retrieves and aggregates all student exam results and performance metrics 
    for an entire class section without strict status restriction.
    """
    try:
        class_section_id = int(class_section_id)
        term_id = int(term_id)
    except (ValueError, TypeError):
        return []

    # Fetch all enrollments for the specified class section[cite: 11]
    enrollments = Enrollment.objects.filter(
        class_section_id=class_section_id
    ).select_related('student')

    if not enrollments.exists():
        return []

    # Create a mapping dictionary for quick enrollment lookup[cite: 11]
    enrollment_map = {e.id: e for e in enrollments}
    enrollment_ids = list(enrollment_map.keys())

    # Fetch all exam results for the enrolled students in a single optimized query[cite: 11]
    results = ExamResult.objects.filter(
        enrollment_id__in=enrollment_ids,
        term_id=term_id
    ).select_related('subject')

    # Return an empty list if no exam results exist for this term and section[cite: 11]
    if not results.exists():
        return []

    # Initialize a dictionary mapping to group academic data per student using defaultdict[cite: 11]
    student_data = defaultdict(lambda: {'enrollment': None, 'subjects': [], 'total_marks': 0, 'obtained_marks': 0})
    
    # Populate data only for students who have actual exam result records entered[cite: 11]
    for res in results:
        e_id = res.enrollment_id
        if student_data[e_id]['enrollment'] is None:
            student_data[e_id]['enrollment'] = enrollment_map.get(e_id)
            
        student_data[e_id]['subjects'].append(res)
        student_data[e_id]['total_marks'] += res.total_marks or 0
        student_data[e_id]['obtained_marks'] += res.obtained_marks or 0

    # Calculate overall percentage for each student, handling division by zero cases safely[cite: 11]
    for e_id, data in student_data.items():
        if data['total_marks'] > 0:
            data['percentage'] = round((data['obtained_marks'] / data['total_marks']) * 100, 2)
        else:
            data['percentage'] = 0

    return list(student_data.values())


# ==============================================================================
# SECTION 2: EMERGENCY OVERRIDE SELECTORS
# ==============================================================================

def get_student_results_for_override(enrollment_id: int, term_id: int):
    """
    Retrieves a specific student's exam result records across subjects 
    to facilitate emergency mark overrides by administrators[cite: 11].
    """
    return ExamResult.objects.filter(
        enrollment_id=enrollment_id, 
        term_id=term_id
    ).select_related('subject')


# ==============================================================================
# SECTION 3: EXAM TERM SELECTORS
# ==============================================================================

def get_exam_terms(search_query=None):
    """
    Retrieves and optionally filters exam term records based on search criteria,
    ordered by academic year and term name[cite: 11].
    """
    queryset = ExamTerm.objects.all().order_by('-academic_year', 'term_name')
    
    # Apply filtering by term name if a search query is provided[cite: 11]
    if search_query:
        queryset = queryset.filter(term_name__icontains=search_query)
        
    return queryset


def get_teacher_exam_terms():
    """
    Returns exam terms belonging strictly to the currently active academic year[cite: 11].
    """
    return ExamTerm.objects.select_related('academic_year').filter(
        academic_year__is_active=True
    ).order_by('term_name')


def get_teacher_subject_allocations(teacher):
    """Returns all regular subject allocations assigned to the teacher[cite: 11]."""
    if not teacher:
        return SubjectAllocation.objects.none()
    return SubjectAllocation.objects.filter(teacher=teacher).select_related(
        'subject', 'class_section__class_level', 'class_section__section'
    )


def get_active_enrollments_for_section(class_section, academic_year):
    """Returns active enrolled students for a specific section and academic year[cite: 11]."""
    if not class_section or not academic_year:
        return Enrollment.objects.none()
    return Enrollment.objects.filter(
        class_section=class_section,
        academic_year=academic_year,
        enrollment_status=Enrollment.EnrollmentStatus.ACTIVE
    ).select_related('student').order_by('roll_no')


def get_exam_results_map(term, subject, enrollments):
    """Returns a dictionary mapping enrollment_id to its existing ExamResult record[cite: 11]."""
    results = ExamResult.objects.filter(
        term=term, subject=subject, enrollment__in=enrollments
    )
    return {res.enrollment_id: res for res in results}










def get_student_exam_portal_data(student, selected_enrollment_id=None, selected_term_id=None):
    """
    Retrieves all enrollments (current and past sessions/classes) for a student,
    all exam terms for the selected enrollment's academic year, and subject-wise
    marks (before announcement) or complete transcript (when term.is_locked is True).
    """
    enrollments = list(
        Enrollment.objects.filter(student=student)
        .select_related(
            'class_section__class_level',
            'class_section__section',
            'academic_year',
        )
        .order_by('-academic_year__year_code', '-id')
    )

    if not enrollments:
        return [], None, [], None, None

    selected_enrollment = None
    if selected_enrollment_id:
        selected_enrollment = next(
            (e for e in enrollments if str(e.id) == str(selected_enrollment_id)),
            None,
        )
    if not selected_enrollment:
        selected_enrollment = next(
            (e for e in enrollments if e.academic_year.is_active),
            enrollments[0],
        )

    terms = list(
        ExamTerm.objects.filter(academic_year=selected_enrollment.academic_year)
        .order_by('id')
    )

    if not terms:
        return enrollments, selected_enrollment, [], None, None

    selected_term = None
    if selected_term_id:
        selected_term = next(
            (t for t in terms if str(t.id) == str(selected_term_id)),
            None,
        )
    if not selected_term:
        selected_term = terms[-1]

    subject_results = list(
        ExamResult.objects.filter(enrollment=selected_enrollment, term=selected_term)
        .select_related('subject')
        .order_by('subject__subject_name')
    )

    is_announced = bool(selected_term.is_locked)

    total_marks = sum((r.total_marks for r in subject_results if r.total_marks is not None), 0)
    obtained_marks = sum((r.obtained_marks for r in subject_results if r.obtained_marks is not None), 0)
    percentage = round((float(obtained_marks) / float(total_marks)) * 100, 2) if total_marks > 0 else 0
    overall_grade = calculate_grade(obtained_marks, total_marks) if total_marks > 0 else '-'
    failed_count = sum(
        1 for r in subject_results
        if r.grade == 'F' or r.result_status == ExamResult.ResultStatus.ABSENT
    )

    term_report = {
        'term': selected_term,
        'is_announced': is_announced,
        'subject_results': subject_results,
        'total_marks': total_marks,
        'obtained_marks': obtained_marks,
        'percentage': percentage,
        'overall_grade': overall_grade,
        'failed_count': failed_count,
    }

    return enrollments, selected_enrollment, terms, selected_term, term_report