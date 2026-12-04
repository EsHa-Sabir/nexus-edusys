from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db.models import ProtectedError
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError

# Local Application Imports
from accounts.decorators import role_required
from accounts.models import Role, Student
from accounts.selectors import get_active_academic_year, get_teacher_profile
from . import selectors
from .models import (
    AcademicYear, Class, Section, Subject, ClassSection, 
    Enrollment, SubjectAllocation, StudyGroup, StudentGroupMap
)
from .forms import (
    AcademicYearForm, ClassForm, SectionForm, SubjectForm, ClassSectionForm, 
    EnrollmentForm, SubjectAllocationForm, StudyGroupForm, StudentGroupMapForm
)
from .services.promotion import PromotionService


# ==========================================
# 1. ACADEMIC YEAR VIEWS
# ==========================================

@role_required(allowed_roles=[Role.ADMIN])
def academic_year_list(request):
    """
    Handles listing, searching, filtering, and bulk deletion of academic years.
    """
    # Handle bulk deletion if the form is submitted via POST
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_ids')
        if selected_ids:
            try:
                # Attempt to delete the selected Academic Years
                AcademicYear.objects.filter(id__in=selected_ids).delete()
                messages.success(request, "Selected Academic Years deleted successfully!")
            except ProtectedError:
                # Prevent deletion if the records are referenced by other database tables
                messages.error(request, "Some selected Academic Years cannot be deleted because they are referenced by other records.")
        else:
            messages.warning(request, "No records selected for deletion.")
        return redirect('academic_year_list')

    # Extract search and filter parameters from the GET request
    search_query = request.GET.get('q')
    is_active_status = request.GET.get('status')
    
    # Fetch filtered academic years using a custom selector
    academic_years = selectors.get_academic_years(search_query, is_active_status)
    
    # Initialize pagination with 10 records per page
    paginator = Paginator(academic_years, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Render the template with the paginated object and search query
    return render(request, 'academics/academic_year_list.html', {
        'page_obj': page_obj,
        'search_query': search_query,
    })


@role_required(allowed_roles=[Role.ADMIN])
def academic_year_create(request):
    """
    Handles the creation of a new Academic Year session.
    """
    if request.method == 'POST':
        form = AcademicYearForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Academic Year added successfully!")
            return redirect('academic_year_list')
    else:
        form = AcademicYearForm()
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Add Academic Year'})


@role_required(allowed_roles=[Role.ADMIN])
def academic_year_update(request, pk):
    """
    Handles updating an existing Academic Year record.
    """
    obj = get_object_or_404(AcademicYear, pk=pk)
    
    if request.method == 'POST':
        form = AcademicYearForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Academic Year updated successfully!")
            return redirect('academic_year_list')
    else:
        form = AcademicYearForm(instance=obj)
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Edit Academic Year'})


@role_required(allowed_roles=[Role.ADMIN])
def academic_year_delete(request, pk):
    """
    Safely deletes an academic year record, handling foreign key restrictions.
    """
    obj = get_object_or_404(AcademicYear, pk=pk)
    try:
        obj.delete()
        messages.success(request, "Academic Year deleted successfully!")
    except ProtectedError:
        messages.error(request, "This Academic Year cannot be deleted because it is referenced by other records.")
        
    return redirect('academic_year_list')


# ==========================================
# 2. CLASS VIEWS
# ==========================================

@role_required(allowed_roles=[Role.ADMIN])
def class_list(request):
    """
    Handles listing, searching, and bulk deletion of base classes (grades).
    """
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_ids')
        if selected_ids:
            try:
                Class.objects.filter(id__in=selected_ids).delete()
                messages.success(request, "Selected Classes deleted successfully!")
            except ProtectedError:
                messages.error(request, "Some selected Classes cannot be deleted because they are referenced by other records.")
        else:
            messages.warning(request, "No records selected for deletion.")
        return redirect('class_list')

    search_query = request.GET.get('q')
    classes = selectors.get_classes(search_query)
    
    return render(request, 'academics/class_list.html', {'classes': classes, 'search_query': search_query})


@role_required(allowed_roles=[Role.ADMIN])
def class_create(request):
    """
    Handles the creation of a new class record.
    """
    if request.method == 'POST':
        form = ClassForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Class added successfully!")
            return redirect('class_list')
    else:
        form = ClassForm()
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Add Class'})


@role_required(allowed_roles=[Role.ADMIN])
def class_update(request, pk):
    """
    Handles updating an existing class record.
    """
    obj = get_object_or_404(Class, pk=pk)
    if request.method == 'POST':
        form = ClassForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Class updated successfully!")
            return redirect('class_list')
    else:
        form = ClassForm(instance=obj)
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Edit Class'})


@role_required(allowed_roles=[Role.ADMIN])
def class_delete(request, pk):
    """
    Safely deletes a class record.
    """
    obj = get_object_or_404(Class, pk=pk)
    try:
        obj.delete()
        messages.success(request, "Class deleted successfully!")
    except ProtectedError:
        messages.error(request, "This Class cannot be deleted because it is referenced by other records.")
        
    return redirect('class_list')


# ==========================================
# 3. SECTION VIEWS
# ==========================================

@role_required(allowed_roles=[Role.ADMIN])
def section_list(request):
    """
    Handles listing, searching, and bulk deletion of class sections.
    """
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_ids')
        if selected_ids:
            try:
                Section.objects.filter(id__in=selected_ids).delete()
                messages.success(request, "Selected Sections deleted successfully!")
            except ProtectedError:
                messages.error(request, "Some selected Sections cannot be deleted because they are referenced by other records.")
        else:
            messages.warning(request, "No records selected for deletion.")
        return redirect('section_list')

    search_query = request.GET.get('q')
    sections = selectors.get_sections(search_query)
    
    return render(request, 'academics/section_list.html', {'sections': sections, 'search_query': search_query})


@role_required(allowed_roles=[Role.ADMIN])
def section_create(request):
    """
    Handles the creation of a new section.
    """
    if request.method == 'POST':
        form = SectionForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Section added successfully!")
            return redirect('section_list')
    else:
        form = SectionForm()
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Add Section'})


@role_required(allowed_roles=[Role.ADMIN])
def section_update(request, pk):
    """
    Handles updating an existing section.
    """
    obj = get_object_or_404(Section, pk=pk)
    if request.method == 'POST':
        form = SectionForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Section updated successfully!")
            return redirect('section_list')
    else:
        form = SectionForm(instance=obj)
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Edit Section'})


@role_required(allowed_roles=[Role.ADMIN])
def section_delete(request, pk):
    """
    Safely deletes a section record.
    """
    obj = get_object_or_404(Section, pk=pk)
    try:
        obj.delete()
        messages.success(request, "Section deleted successfully!")
    except ProtectedError:
        messages.error(request, "This Section cannot be deleted because it is referenced by other records.")
        
    return redirect('section_list')


# ==========================================
# 4. SUBJECT VIEWS
# ==========================================

@role_required(allowed_roles=[Role.ADMIN])
def subject_list(request):
    """
    Handles listing, searching, filtering by type, and bulk deletion of subjects.
    """
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_ids')
        if selected_ids:
            try:
                Subject.objects.filter(id__in=selected_ids).delete()
                messages.success(request, "Selected Subjects deleted successfully!")
            except ProtectedError:
                messages.error(request, "Some selected Subjects cannot be deleted because they are referenced by other records.")
        else:
            messages.warning(request, "No records selected for deletion.")
        return redirect('subject_list')

    search_query = request.GET.get('q')
    subject_type = request.GET.get('type')
    
    subjects = selectors.get_subjects(search_query, subject_type)
    
    return render(request, 'academics/subject_list.html', {
        'subjects': subjects, 
        'search_query': search_query
    })


@role_required(allowed_roles=[Role.ADMIN])
def subject_create(request):
    """
    Handles the creation of a new subject record.
    """
    if request.method == 'POST':
        form = SubjectForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Subject added successfully!")
            return redirect('subject_list')
    else:
        form = SubjectForm()
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Add Subject'})


@role_required(allowed_roles=[Role.ADMIN])
def subject_update(request, pk):
    """
    Handles updating an existing subject record.
    """
    obj = get_object_or_404(Subject, pk=pk)
    if request.method == 'POST':
        form = SubjectForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Subject updated successfully!")
            return redirect('subject_list')
    else:
        form = SubjectForm(instance=obj)
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Edit Subject'})


@role_required(allowed_roles=[Role.ADMIN])
def subject_delete(request, pk):
    """
    Safely deletes a subject record.
    """
    obj = get_object_or_404(Subject, pk=pk)
    try:
        obj.delete()
        messages.success(request, "Subject deleted successfully!")
    except ProtectedError:
        messages.error(request, "This Subject cannot be deleted because it is referenced by other records.")
        
    return redirect('subject_list')


# ==========================================
# 5. CLASS SECTION VIEWS
# ==========================================

@role_required(allowed_roles=[Role.ADMIN])
def class_section_list(request):
    """
    Handles listing, searching, pagination, and bulk deletion of class-section mappings.
    """
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_ids')
        if selected_ids:
            try:
                ClassSection.objects.filter(id__in=selected_ids).delete()
                messages.success(request, "Selected Class Sections deleted successfully!")
            except ProtectedError:
                messages.error(request, "Some records cannot be deleted because they are referenced elsewhere.")
        return redirect('class_section_list')

    search_query = request.GET.get('q')
    class_sections = selectors.get_class_sections(search_query)
    paginator = Paginator(class_sections, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'academics/class_section_list.html', {'page_obj': page_obj, 'search_query': search_query})


@role_required(allowed_roles=[Role.ADMIN])
def class_section_create(request):
    """
    Handles creating a new class-section link and assigning a teacher in-charge.
    """
    if request.method == 'POST':
        form = ClassSectionForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Class Section created successfully!")
            return redirect('class_section_list')
    else:
        form = ClassSectionForm()
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Add Class Section'})


@role_required(allowed_roles=[Role.ADMIN])
def class_section_update(request, pk):
    """
    Handles updating an existing class-section mapping.
    """
    obj = get_object_or_404(ClassSection, pk=pk)
    if request.method == 'POST':
        form = ClassSectionForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Class Section updated successfully!")
            return redirect('class_section_list')
    else:
        form = ClassSectionForm(instance=obj)
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Edit Class Section'})


@role_required(allowed_roles=[Role.ADMIN])
def class_section_delete(request, pk):
    """
    Safely deletes a class-section mapping.
    """
    obj = get_object_or_404(ClassSection, pk=pk)
    try:
        obj.delete()
        messages.success(request, "Class Section deleted successfully!")
    except ProtectedError:
        messages.error(request, "Cannot delete this record because it is referenced in enrollments.")
        
    return redirect('class_section_list')


# ==========================================
# 6. ENROLLMENT VIEWS
# ==========================================

@role_required(allowed_roles=[Role.ADMIN])
def enrollment_list(request):
    """
    Handles listing, searching, filtering, pagination, and bulk deletion of student enrollments.
    """
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_ids')
        if selected_ids:
            try:
                Enrollment.objects.filter(id__in=selected_ids).delete()
                messages.success(request, "Selected Enrollments deleted successfully!")
            except ProtectedError:
                messages.error(request, "Cannot delete selected records.")
        return redirect('enrollment_list')

    search_query = request.GET.get('q')
    academic_year_id = request.GET.get('year')
    selected_status = request.GET.get('status')

    enrollments = selectors.get_enrollments(search_query, academic_year_id, selected_status)
    paginator = Paginator(enrollments, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    academic_years = AcademicYear.objects.all()
    status_choices = Enrollment.EnrollmentStatus.choices
    
    return render(request, 'academics/enrollment_list.html', {
        'page_obj': page_obj,
        'academic_years': academic_years,
        'search_query': search_query,
        'status_choices': status_choices,
        'selected_status': selected_status
    })


@role_required(allowed_roles=[Role.ADMIN])
def enrollment_create(request):
    """
    Handles student enrollment into classes for academic sessions.
    """
    if request.method == 'POST':
        form = EnrollmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Student enrolled successfully!")
            return redirect('enrollment_list')
        else:
            messages.error(request, "Failed to enroll. Please check the errors below.")
    else:
        form = EnrollmentForm()
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Enroll Student'})


@role_required(allowed_roles=[Role.ADMIN])
def enrollment_update(request, pk):
    """
    Handles updating an existing student enrollment record.
    """
    obj = get_object_or_404(Enrollment, pk=pk)
    if request.method == 'POST':
        form = EnrollmentForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Enrollment record updated successfully!")
            return redirect('enrollment_list')
    else:
        form = EnrollmentForm(instance=obj)
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Edit Enrollment'})


@role_required(allowed_roles=[Role.ADMIN])
def enrollment_delete(request, pk):
    """
    Safely deletes an enrollment record.
    """
    obj = get_object_or_404(Enrollment, pk=pk)
    try:
        obj.delete()
        messages.success(request, "Enrollment deleted successfully!")
    except ProtectedError:
        messages.error(request, "Cannot delete this enrollment.")
        
    return redirect('enrollment_list')


# ==========================================
# 7. SUBJECT ALLOCATION VIEWS
# ==========================================

@role_required(allowed_roles=[Role.ADMIN])
def subject_allocation_list(request):
    """
    Handles listing, searching, pagination, and bulk deletion of teacher subject allocations.
    """
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_ids')
        if selected_ids:
            try:
                SubjectAllocation.objects.filter(id__in=selected_ids).delete()
                messages.success(request, "Selected allocations deleted successfully!")
            except ProtectedError:
                messages.error(request, "Cannot delete selected allocations.")
        return redirect('subject_allocation_list')

    search_query = request.GET.get('q')
    allocations = selectors.get_subject_allocations(search_query)
    paginator = Paginator(allocations, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'academics/subject_allocation_list.html', {'page_obj': page_obj, 'search_query': search_query})


@role_required(allowed_roles=[Role.ADMIN])
def subject_allocation_create(request):
    """
    Handles allocating a subject to a teacher within a class-section.
    """
    if request.method == 'POST':
        form = SubjectAllocationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Subject allocated successfully!")
            return redirect('subject_allocation_list')
    else:
        form = SubjectAllocationForm()
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Allocate Subject'})


@role_required(allowed_roles=[Role.ADMIN])
def subject_allocation_update(request, pk):
    """
    Handles updating an existing subject allocation record.
    """
    obj = get_object_or_404(SubjectAllocation, pk=pk)
    if request.method == 'POST':
        form = SubjectAllocationForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Allocation updated successfully!")
            return redirect('subject_allocation_list')
    else:
        form = SubjectAllocationForm(instance=obj)
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Edit Allocation'})


@role_required(allowed_roles=[Role.ADMIN])
def subject_allocation_delete(request, pk):
    """
    Safely deletes a subject allocation record.
    """
    obj = get_object_or_404(SubjectAllocation, pk=pk)
    try:
        obj.delete()
        messages.success(request, "Allocation deleted successfully!")
    except ProtectedError:
        messages.error(request, "Cannot delete this allocation.")
        
    return redirect('subject_allocation_list')


# ==========================================
# 8. STUDY GROUP VIEWS
# ==========================================

@role_required(allowed_roles=[Role.ADMIN])
def study_group_list(request):
    """
    Handles listing, searching, pagination, and bulk deletion of study groups (electives).
    """
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_ids')
        if selected_ids:
            try:
                StudyGroup.objects.filter(id__in=selected_ids).delete()
                messages.success(request, "Selected Study Groups deleted!")
            except ProtectedError:
                messages.error(request, "Cannot delete selected groups.")
        return redirect('study_group_list')

    search_query = request.GET.get('q')
    groups = selectors.get_study_groups(search_query)
    paginator = Paginator(groups, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'academics/study_group_list.html', {'page_obj': page_obj, 'search_query': search_query})


@role_required(allowed_roles=[Role.ADMIN])
def study_group_create(request):
    """
    Handles creating a new study group.
    """
    if request.method == 'POST':
        form = StudyGroupForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Study Group created successfully!")
            return redirect('study_group_list')
    else:
        form = StudyGroupForm()
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Add Study Group'})


@role_required(allowed_roles=[Role.ADMIN])
def study_group_update(request, pk):
    """
    Handles updating an existing study group.
    """
    obj = get_object_or_404(StudyGroup, pk=pk)
    if request.method == 'POST':
        form = StudyGroupForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Study Group updated successfully!")
            return redirect('study_group_list')
    else:
        form = StudyGroupForm(instance=obj)
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Edit Study Group'})


@role_required(allowed_roles=[Role.ADMIN])
def study_group_delete(request, pk):
    """
    Safely deletes a study group.
    """
    obj = get_object_or_404(StudyGroup, pk=pk)
    try:
        obj.delete()
        messages.success(request, "Study Group deleted successfully!")
    except ProtectedError:
        messages.error(request, "Cannot delete this Study Group.")
        
    return redirect('study_group_list')


# ==========================================
# 9. STUDENT GROUP MAP VIEWS
# ==========================================

@role_required(allowed_roles=[Role.ADMIN])
def student_group_map_list(request):
    """
    Handles listing, searching, pagination, and bulk deletion of student group mappings.
    """
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_ids')
        if selected_ids:
            try:
                StudentGroupMap.objects.filter(id__in=selected_ids).delete()
                messages.success(request, "Selected Mappings deleted!")
            except ProtectedError:
                messages.error(request, "Cannot delete selected Mappings.")
        return redirect('student_group_map_list')

    search_query = request.GET.get('q')
    group_maps = selectors.get_student_group_maps(search_query)
    paginator = Paginator(group_maps, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'academics/student_group_map_list.html', {'page_obj': page_obj, 'search_query': search_query})


@role_required(allowed_roles=[Role.ADMIN])
def student_group_map_create(request):
    """
    Handles mapping an enrolled student to an elective study group.
    """
    if request.method == 'POST':
        form = StudentGroupMapForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Student mapped to group successfully!")
            return redirect('student_group_map_list')
    else:
        form = StudentGroupMapForm()
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Map Student to Group'})


@role_required(allowed_roles=[Role.ADMIN])
def student_group_map_update(request, pk):
    """
    Handles updating an existing student-group mapping.
    """
    obj = get_object_or_404(StudentGroupMap, pk=pk)
    if request.method == 'POST':
        form = StudentGroupMapForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Mapping updated successfully!")
            return redirect('student_group_map_list')
    else:
        form = StudentGroupMapForm(instance=obj)
        
    return render(request, 'academics/generic_form.html', {'form': form, 'title': 'Edit Mapping'})


@role_required(allowed_roles=[Role.ADMIN])
def student_group_map_delete(request, pk):
    """
    Safely deletes a student group mapping record.
    """
    obj = get_object_or_404(StudentGroupMap, pk=pk)
    try:
        obj.delete()
        messages.success(request, "Mapping deleted successfully!")
    except ProtectedError:
        messages.error(request, "Cannot delete this mapping.")
        
    return redirect('student_group_map_list')


# ==========================================
# 10. PROMOTION VIEWS
# ==========================================

@role_required(allowed_roles=[Role.ADMIN])
def run_annual_promotion(request):
    """
    Executes the annual student promotion process across the school.
    """
    if request.method == "POST":
        try:
            summary = PromotionService.promote_students()
            
            success_msg = (
                f"Promotion Successful! Promoted: {summary['promoted']}, "
                f"Supply: {summary['supply']}, Repeated: {summary['repeated']}, "
                f"Graduated: {summary['graduated']}. "
                f"New Academic Year is now {summary['next_academic_year']}."
            )
            messages.success(request, success_msg)
            
        except ValidationError as e:
            error_msg = ", ".join(e.messages)
            messages.error(request, f"Promotion Failed: {error_msg}")
            
        except Exception as e:
            messages.error(request, f"System Error: {str(e)}")
            
    return redirect('academic_year_list')








@role_required(allowed_roles=[Role.STUDENT])
def student_subjects_view(request):
    """
    Displays all regular subjects and elective study groups assigned to the
    logged-in student for the active academic year.
    """
    student = get_object_or_404(Student, user=request.user)
    enrollment, regular_allocations, study_group_maps = selectors.get_student_enrolled_subjects(student)
    is_active_enrollment = bool(enrollment and enrollment.enrollment_status == Enrollment.EnrollmentStatus.ACTIVE)

    context = {
        'student': student,
        'enrollment': enrollment,
        'is_active_enrollment': is_active_enrollment,
        'regular_allocations': regular_allocations,
        'study_group_maps': study_group_maps,
        'total_subjects': regular_allocations.count() + study_group_maps.count(),
    }
    return render(request, 'academics/student_subjects.html', context)