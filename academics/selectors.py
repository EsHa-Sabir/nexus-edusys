from django.db.models import Q
from .models import (
    AcademicYear, 
    Class, 
    Section, 
    Subject, 
    ClassSection, 
    Enrollment, 
    SubjectAllocation, 
    StudyGroup, 
    StudentGroupMap
)

# =====================================================================
# SECTION A: CORE ACADEMIC INFRASTRUCTURE
# Query functions to fetch and filter foundational school data such as 
# Academic Years, Classes, Sections, and Subjects.
# =====================================================================

def get_academic_years(search_query=None, is_active_status=None):
    """
    Retrieves a queryset of Academic Years, optionally filtered by a search term 
    and their active status.
    """
    # Initialize the base queryset and order it descending by year_code (latest first)
    qs = AcademicYear.objects.all().order_by('-year_code')
    
    # Filter by search term if provided (case-insensitive partial match on year_code)
    if search_query:
        qs = qs.filter(year_code__icontains=search_query)
    
    # Filter by active status if a value is provided
    if is_active_status is not None:
        # Expects string values 'True' or 'False' coming from URL query parameters
        if is_active_status.lower() == 'true':
            qs = qs.filter(is_active=True)
        elif is_active_status.lower() == 'false':
            qs = qs.filter(is_active=False)
            
    return qs


def get_classes(search_query=None):
    """
    Retrieves a queryset of Base Classes, optionally filtered by class name.
    """
    # Initialize the base queryset for all classes
    qs = Class.objects.all()
    
    # Apply a case-insensitive search filter on the class name if a query exists
    if search_query:
        qs = qs.filter(class_name__icontains=search_query)
        
    return qs


def get_sections(search_query=None):
    """
    Retrieves a queryset of Sections, optionally filtered by section name.
    """
    # Initialize the base queryset for all sections
    qs = Section.objects.all()
    
    # Apply a case-insensitive search filter on the section name if a query exists
    if search_query:
        qs = qs.filter(section_name__icontains=search_query)
        
    return qs


def get_subjects(search_query=None, subject_type=None):
    """
    Retrieves a queryset of Subjects, optionally filtered by name and type.
    """
    # Initialize the base queryset for all subjects
    qs = Subject.objects.all()
    
    # Apply a case-insensitive search filter on the subject name if provided
    if search_query:
        qs = qs.filter(subject_name__icontains=search_query)
        
    # Apply an exact match filter for subject type (e.g., 'Compulsory' or 'Elective')
    if subject_type:
        qs = qs.filter(subject_type=subject_type)
        
    return qs


# =====================================================================
# SECTION B: CLASS MANAGEMENT & SUBJECT ALLOCATION
# Query functions to fetch complex relations like Class-Sections 
# and the subjects assigned to specific teachers within those classes.
# =====================================================================

def get_class_sections(search_query=None):
    """
    Retrieves a queryset of ClassSections with optimized database queries, 
    optionally filtered by class name, section name, or teacher name.
    """
    # Use select_related to perform SQL JOINs and prevent N+1 query performance issues 
    # when accessing foreign key attributes (class_level, section, class_teacher)
    qs = ClassSection.objects.select_related('class_level', 'section', 'class_teacher').all()
    
    if search_query:
        # Use Q objects to perform an SQL 'OR' operation across multiple fields
        qs = qs.filter(
            Q(class_level__class_name__icontains=search_query) |
            Q(section__section_name__icontains=search_query) |
            Q(class_teacher__first_name__icontains=search_query) |
            Q(class_teacher__last_name__icontains=search_query)
        )
        
    return qs


def get_subject_allocations(search_query=None):
    """
    Retrieves a queryset of Subject Allocations to teachers, optimized for 
    foreign key lookups and optionally filtered by search terms.
    """
    # Optimize database hits by joining related class_section, subject, and teacher tables
    qs = SubjectAllocation.objects.select_related(
        'class_section__class_level', 
        'class_section__section', 
        'subject', 
        'teacher'
    ).all()
    
    if search_query:
        # Search across subject name, teacher's first name, or the class name
        qs = qs.filter(
            Q(subject__subject_name__icontains=search_query) |
            Q(teacher__first_name__icontains=search_query) |
            Q(class_section__class_level__class_name__icontains=search_query)
        )
        
    return qs


# =====================================================================
# SECTION C: STUDENT ENROLLMENT
# Query function to manage and filter student admissions and yearly enrollments.
# =====================================================================

def get_enrollments(search_query=None, academic_year_id=None, enrollment_status=None):
    """
    Retrieves a queryset of student Enrollments, optimized with select_related 
    and filterable by student details, academic year, and status.
    """
    # Perform SQL JOINs on student, class_section (and its nested foreign keys), and academic_year
    qs = Enrollment.objects.select_related(
        'student', 
        'class_section__class_level', 
        'class_section__section', 
        'academic_year'
    ).all()
    
    if search_query:
        # Search by student's first name, last name, or their assigned roll number
        qs = qs.filter(
            Q(student__first_name__icontains=search_query) |
            Q(student__last_name__icontains=search_query) |
            Q(roll_no__icontains=search_query)
        )
        
    # Exact match filter for a specific Academic Year ID
    if academic_year_id:
        qs = qs.filter(academic_year_id=academic_year_id)
        
    # Filter by specific enrollment status (e.g., Active, Dropped, Completed)
    if enrollment_status:
        qs = qs.filter(enrollment_status=enrollment_status)
        
    return qs


# =====================================================================
# SECTION D: ELECTIVES & STUDY GROUPS
# Query functions to manage optional study paths (e.g., for 9th/10th grade)
# and mapping students to these specific elective groups.
# =====================================================================

def get_study_groups(search_query=None):
    """
    Retrieves a queryset of Study Groups (Electives), optionally filtered 
    by group name, subject, or class.
    """
    # Fetch related class_level, subject, and teacher data in a single query
    qs = StudyGroup.objects.select_related('class_level', 'subject', 'teacher').all()
    
    if search_query:
        # Search across the custom group name, the subject name, or the class level name
        qs = qs.filter(
            Q(group_name__icontains=search_query) |
            Q(subject__subject_name__icontains=search_query) |
            Q(class_level__class_name__icontains=search_query)
        )
        
    return qs


def get_student_group_maps(search_query=None):
    """
    Retrieves a queryset mapping enrolled students to their chosen Study Groups.
    """
    # Deep join to fetch study group details and the associated student's details efficiently
    qs = StudentGroupMap.objects.select_related(
        'study_group__subject', 
        'study_group__class_level', 
        'enrollment__student'
    ).all()
    
    if search_query:
        # Search by the enrolled student's first/last name or the name of the study group
        qs = qs.filter(
            Q(enrollment__student__first_name__icontains=search_query) |
            Q(enrollment__student__last_name__icontains=search_query) |
            Q(study_group__group_name__icontains=search_query)
        )
        
    return qs




def get_student_enrolled_subjects(student):
    """
    Retrieves the active enrollment, regular subject allocations, and elective
    study groups mapped to a student for the active academic year.
    """
    active_enrollment = Enrollment.objects.filter(
        student=student,
        academic_year__is_active=True
    ).select_related(
        'class_section__class_level',
        'class_section__section',
        'class_section__class_teacher',
        'academic_year'
    ).first()

    if not active_enrollment or active_enrollment.enrollment_status != Enrollment.EnrollmentStatus.ACTIVE:
        return active_enrollment, SubjectAllocation.objects.none(), StudentGroupMap.objects.none()

    regular_allocations = SubjectAllocation.objects.filter(
        class_section=active_enrollment.class_section
    ).select_related('subject', 'teacher', 'class_section__class_level', 'class_section__section')

    study_group_maps = StudentGroupMap.objects.filter(
        enrollment=active_enrollment
    ).select_related('study_group__subject', 'study_group__teacher', 'study_group__class_level')

    return active_enrollment, regular_allocations, study_group_maps