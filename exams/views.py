from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.forms import modelformset_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from academics.models import ClassSection, Enrollment, SubjectAllocation
from accounts.decorators import role_required
from accounts.models import Role, Student

from .forms import ExamResultOverrideForm, ExamTermForm
from .models import ExamResult, ExamTerm
from .selectors import (
    get_active_enrollments_for_section,
    get_class_term_results_for_admin,
    get_exam_results_map,
    get_exam_terms,
    get_student_exam_portal_data,
    get_student_results_for_override,
    get_teacher_exam_terms,
    get_teacher_subject_allocations,
)
from .services import calculate_grade, save_exam_marks


# ==============================================================================
# SECTION 1: EXAM RESULT OVERSIGHT & MANAGEMENT VIEWS
# ==============================================================================

@role_required([Role.ADMIN])
def admin_result_oversight_view(request):
    """
    Provides an administrative oversight interface to filter, review, 
    and analyze class-wide student exam results for specific terms and sections.
    """
    terms = ExamTerm.objects.all()
    sections = ClassSection.objects.select_related('class_level', 'section').all()
    
    results_data = None
    selected_term = request.GET.get('term_id')
    selected_section = request.GET.get('section_id')

    # If both term and section filters are selected, retrieve the aggregated class results safely[cite: 12]
    if selected_term and selected_section:
        try:
            results_data = get_class_term_results_for_admin(selected_section, selected_term)
        except Exception:
            results_data = []

    context = {
        'terms': terms,
        'sections': sections,
        'results_data': results_data,
        'selected_term': selected_term,
        'selected_section': selected_section
    }
    return render(request, 'exams/admin_result_oversight.html', context)


@role_required([Role.ADMIN])
def admin_emergency_override_view(request, enrollment_id, term_id):
    """
    Allows administrators to perform an emergency override on student exam marks 
    using a dynamic model formset for a specific enrollment and term[cite: 12].
    """
    enrollment = get_object_or_404(Enrollment, id=enrollment_id)
    term = get_object_or_404(ExamTerm, id=term_id)
    
    # Initialize model formset for editing multiple subject results simultaneously[cite: 12]
    ResultFormSet = modelformset_factory(ExamResult, form=ExamResultOverrideForm, extra=0)
    queryset = get_student_results_for_override(enrollment_id, term_id)
    
    if request.method == 'POST':
        formset = ResultFormSet(request.POST, queryset=queryset)
        if formset.is_valid():
            instances = formset.save(commit=False)
            for instance in instances:
                # Recalculate grades and update statuses based on entered marks[cite: 12]
                if instance.total_marks and instance.total_marks > 0:
                    instance.grade = calculate_grade(instance.obtained_marks, instance.total_marks)
                    instance.result_status = ExamResult.ResultStatus.PRESENT
                else:
                    instance.grade = 'F'
                    instance.result_status = ExamResult.ResultStatus.PRESENT
                
                instance.save()
            
            messages.success(request, f"Marks for {enrollment.student} have been successfully overridden.")
            
            # Redirect back to the oversight view with the pre-selected term and section parameters[cite: 12]
            base_url = reverse('admin_result_oversight')
            query_string = f"?term_id={term.id}&section_id={enrollment.class_section.id}"
            return redirect(base_url + query_string)
        else:
            messages.error(request, "Invalid form data. Please correct the marks and try again.")
    else:
        formset = ResultFormSet(queryset=queryset)

    context = {
        'formset': formset,
        'enrollment': enrollment,
        'term': term
    }
    return render(request, 'exams/admin_emergency_override.html', context)


@role_required([Role.ADMIN])
def admin_print_single_result_card_view(request, enrollment_id, term_id):
    """
    Generates a detailed, professional individual student result card 
    suitable for printing and official record-keeping[cite: 12].
    """
    enrollment = get_object_or_404(Enrollment, id=enrollment_id)
    term = get_object_or_404(ExamTerm, id=term_id)
    
    # Retrieve all subject result records for the specific student and term[cite: 12]
    subject_results = ExamResult.objects.filter(
        enrollment=enrollment, 
        term=term
    ).select_related('subject')

    # Calculate aggregate total and obtained marks across all registered subjects[cite: 12]
    total_marks_all = sum(res.total_marks for res in subject_results if res.total_marks)
    obtained_marks_all = sum(res.obtained_marks for res in subject_results if res.obtained_marks)
    
    percentage = 0
    if total_marks_all > 0:
        percentage = round((obtained_marks_all / total_marks_all) * 100, 2)

    context = {
        'enrollment': enrollment,
        'term': term,
        'subject_results': subject_results,
        'total_marks_all': total_marks_all,
        'obtained_marks_all': obtained_marks_all,
        'percentage': percentage,
    }
    return render(request, 'exams/admin_print_single_result.html', context)


# ==============================================================================
# SECTION 2: EXAM TERM ADMINISTRATION & MANAGEMENT VIEWS
# ==============================================================================

@role_required(allowed_roles=[Role.ADMIN])
def exam_term_list(request):
    """
    Displays a paginated and filterable list of all exam terms, 
    supporting search queries and bulk deletion actions[cite: 12].
    """
    # Handle bulk deletion actions submitted via POST requests[cite: 12]
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_ids')
        if selected_ids:
            ExamTerm.objects.filter(id__in=selected_ids).delete()
            messages.success(request, "Selected Exam Terms deleted successfully!")
        else:
            messages.warning(request, "No records selected for deletion.")
        return redirect('exam_term_list')

    # Capture search queries and retrieve filtered querysets[cite: 12]
    search_query = request.GET.get('search', '')
    terms_qs = get_exam_terms(search_query=search_query)
    
    # Paginate exam term records (10 entries per page)[cite: 12]
    paginator = Paginator(terms_qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'terms': page_obj.object_list,
        'page_obj': page_obj,
        'search_query': search_query,
    }
    return render(request, 'exams/exam_term_list.html', context)


@role_required(allowed_roles=[Role.ADMIN])
def add_exam_term(request):
    """
    Handles the creation and registration of a new exam term record[cite: 12].
    """
    if request.method == 'POST':
        form = ExamTermForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Exam Term successfully created!")
            return redirect('exam_term_list')
    else:
        form = ExamTermForm()
        
    context = {
        'form': form,
        'action': 'Add'
    }
    return render(request, 'exams/exam_term_form.html', context)


@role_required(allowed_roles=[Role.ADMIN])
def edit_exam_term(request, pk):
    """
    Handles updating an existing exam term record identified by its primary key[cite: 12].
    """
    term = get_object_or_404(ExamTerm, pk=pk)
    
    if request.method == 'POST':
        form = ExamTermForm(request.POST, instance=term)
        if form.is_valid():
            form.save()
            messages.success(request, "Exam Term successfully updated!")
            return redirect('exam_term_list')
    else:
        form = ExamTermForm(instance=term)
        
    context = {
        'form': form,
        'action': 'Edit'
    }
    return render(request, 'exams/exam_term_form.html', context)


@role_required(allowed_roles=[Role.ADMIN])
def delete_exam_term(request, pk):
    """
    Permanently deletes an individual exam term record by its primary key[cite: 12].
    """
    term = get_object_or_404(ExamTerm, pk=pk)
    
    term_name = term.term_name
    term.delete()
    messages.success(request, f"Exam Term '{term_name}' successfully deleted!")
    
    return redirect('exam_term_list')


# ==============================================================================
# SECTION 3: TEACHER PORTAL EXAM VIEWS
# ==============================================================================

@role_required([Role.TEACHER])
def teacher_exam_term_list_view(request):
    """Renders only active academic year's exam terms for teachers[cite: 12]."""
    terms = get_teacher_exam_terms()
    context = {'terms': terms}
    return render(request, 'exams/teacher_exam_terms.html', context)


@role_required([Role.TEACHER])
def teacher_exam_marks_entry_view(request, term_id):
    """Handles teacher exam marks entry with active academic year validation[cite: 12]."""
    teacher = getattr(request.user, 'teacher_profile', None)
    term = get_object_or_404(ExamTerm, id=term_id)

    # Security check: Block access if the exam term's academic year is not active[cite: 12]
    if not term.academic_year.is_active:
        messages.error(request, "Access Denied: You cannot enter or edit marks for inactive academic year terms.")
        return redirect('teacher_exam_terms')

    allocations = get_teacher_subject_allocations(teacher)
    selected_alloc_id = request.GET.get('alloc_id')
    active_allocation = None
    students_data = []

    if selected_alloc_id:
        active_allocation = get_object_or_404(SubjectAllocation, id=selected_alloc_id, teacher=teacher)
        class_section = active_allocation.class_section
        subject = active_allocation.subject

        enrollments = get_active_enrollments_for_section(class_section, term.academic_year)

        if request.method == 'POST':
            try:
                save_exam_marks(
                    term=term,
                    subject=subject,
                    enrollments=enrollments,
                    post_data=request.POST
                )
                messages.success(request, f"Marks for {subject.subject_name} ({class_section}) saved successfully!")
                return redirect(reverse('teacher_exam_marks_entry', args=[term.id]) + f"?alloc_id={active_allocation.id}")
            
            except ValidationError as e:
                error_dict = getattr(e, 'message_dict', None)
                if error_dict:
                    err_msg = " | ".join([f"{field.capitalize()}: {', '.join(msgs)}" for field, msgs in error_dict.items()])
                else:
                    err_msg = e.messages[0] if hasattr(e, 'messages') else str(e)
                messages.error(request, f"Validation Error: {err_msg}")
            
            except Exception as ex:
                messages.error(request, f"An unexpected error occurred: {str(ex)}")

        results_map = get_exam_results_map(term, subject, enrollments)

        for enr in enrollments:
            res = results_map.get(enr.id)
            students_data.append({
                'enrollment': enr,
                'result': res,
            })

    context = {
        'term': term,
        'allocations': allocations,
        'active_allocation': active_allocation,
        'students_data': students_data,
    }
    return render(request, 'exams/teacher_exam_marks_entry.html', context)




@role_required([Role.STUDENT])
def student_exam_results_view(request):
    """
    Displays term-wise exam results across current and previous class enrollments.
    Shows individual subject marks when term is open, and full grades/totals/percentage
    when term.is_locked is True.
    """
    student = get_object_or_404(Student, user=request.user)
    selected_enrollment_id = request.GET.get('enrollment_id')
    selected_term_id = request.GET.get('term_id')

    enrollments, selected_enrollment, terms, selected_term, term_report = get_student_exam_portal_data(
        student,
        selected_enrollment_id=selected_enrollment_id,
        selected_term_id=selected_term_id,
    )

    is_active_enrollment = bool(
        selected_enrollment
        and selected_enrollment.academic_year.is_active
        and selected_enrollment.enrollment_status == Enrollment.EnrollmentStatus.ACTIVE
    )

    context = {
        'student': student,
        'enrollments': enrollments,
        'selected_enrollment': selected_enrollment,
        'is_active_enrollment': is_active_enrollment,
        'terms': terms,
        'selected_term': selected_term,
        'term_report': term_report,
    }
    return render(request, 'exams/student_results.html', context)