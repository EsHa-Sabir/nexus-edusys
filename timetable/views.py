from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.core.exceptions import ValidationError

from academics.models import ClassSection
from accounts.decorators import role_required
from accounts.models import Role
from .models import Timetable
from .forms import TimetableForm
from . import selectors


# ==============================================================================
# 1. TIMETABLE MANAGEMENT & CRUD VIEWS
# ==============================================================================

@role_required(allowed_roles=[Role.ADMIN])
def timetable_manager_view(request):
    """
    Renders the administrative timetable management dashboard, displaying the 
    grid schedule for a selected class section across days and periods.
    """
    # Fetch all class sections optimized with select_related for related level and section entities
    all_sections = ClassSection.objects.select_related('class_level', 'section').all()
    section_id = request.GET.get('section_id')
    
    selected_section = None
    grid_data = {}
    days = [day[0] for day in Timetable.Days.choices]
    periods = list(range(1, 9)) # Assume a maximum of 8 operational periods per day
    
    if section_id:
        selected_section = get_object_or_404(ClassSection, id=section_id)
        timetables = selectors.get_timetable_for_section(selected_section)

        # Map timetable period entries into a grid structure categorized by day and period number
        grid_data = {day: {} for day in days}
        for entry in timetables:
            grid_data[entry.day][entry.period_number] = entry

    context = {
        'all_sections': all_sections,
        'selected_section': selected_section,
        'days': days,
        'periods': periods,
        'grid_data': grid_data,
    }
    return render(request, 'timetable/manager.html', context)


@role_required(allowed_roles=[Role.ADMIN])
def timetable_create_view(request, section_id):
    """
    Handles the creation of a new timetable period slot for a specified class section.
    """
    class_section = get_object_or_404(ClassSection, id=section_id)
    
    if request.method == 'POST':
        form = TimetableForm(request.POST, class_section=class_section)
        if form.is_valid():
            try:
                # The model's clean() method is called automatically during save execution
                form.save() 
                messages.success(request, "Timetable slot added successfully!")
                return redirect(f"/timetable/?section_id={class_section.id}")
            except ValidationError as e:
                # Catch model-level validation errors and attach them globally to the form instance
                form.add_error(None, e)
    else:
        form = TimetableForm(class_section=class_section)
    
    return render(request, 'timetable/timetable_form.html', {
        'form': form, 
        'class_section': class_section
    })


@role_required(allowed_roles=[Role.ADMIN])
def timetable_delete_view(request, pk):
    """
    Deletes an existing timetable period record and redirects back to the section timetable view.
    """
    timetable = get_object_or_404(Timetable, pk=pk)
    
    section_id = None
    if timetable.subject_allocation:
        section_id = timetable.subject_allocation.class_section.id
    elif timetable.study_group:
        section = ClassSection.objects.filter(class_level=timetable.study_group.class_level).first()
        if section:
            section_id = section.id
            
    timetable.delete()
    messages.success(request, "Timetable slot deleted successfully.")
    
    if section_id:
        return redirect(f"/timetable/?section_id={section_id}")
    return redirect('timetable_manager')


@role_required(allowed_roles=[Role.ADMIN])
def timetable_update_view(request, pk):
    """
    Handles updating an existing timetable period slot for a specified class section.
    """
    timetable = get_object_or_404(Timetable, pk=pk)
    
    section_id = None
    if timetable.subject_allocation:
        section_id = timetable.subject_allocation.class_section.id
    elif timetable.study_group:
        sec = ClassSection.objects.filter(class_level=timetable.study_group.class_level).first()
        if sec:
            section_id = sec.id
            
    class_section = get_object_or_404(ClassSection, id=section_id) if section_id else None

    if request.method == 'POST':
        form = TimetableForm(request.POST, instance=timetable, class_section=class_section)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Timetable slot updated successfully!")
                return redirect(f"/timetable/?section_id={section_id}")
            except ValidationError as e:
                form.add_error(None, e)
    else:
        form = TimetableForm(instance=timetable, class_section=class_section)
    
    return render(request, 'timetable/timetable_form.html', {
        'form': form, 
        'class_section': class_section
    })
    
    
    
    
    

@role_required(allowed_roles=[Role.TEACHER])
def teacher_timetable_view(request):
    """
    Renders the teacher's weekly timetable grid showing days and periods.
    """
    teacher = getattr(request.user, 'teacher_profile', None)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('teacher_dashboard')

    timetables = selectors.get_timetable_for_teacher(teacher)
    
    days = [day[0] for day in Timetable.Days.choices]
    periods = list(range(1, 9)) # Assume a maximum of 8 operational periods per day
    
    grid_data = {day: {} for day in days}
    for entry in timetables:
        grid_data[entry.day][entry.period_number] = entry

    has_timetable = timetables.exists()

    context = {
        'days': days,
        'periods': periods,
        'grid_data': grid_data,
        'has_timetable': has_timetable,
    }
    return render(request, 'timetable/teacher_timetable.html', context)




from academics.models import ClassSection, Enrollment
from accounts.models import Student


@role_required(allowed_roles=[Role.STUDENT])
def student_timetable_view(request):
    """
    Renders the student's weekly timetable grid showing subjects, period timings,
    and assigned teachers for their active class-section and study groups.
    """
    student = get_object_or_404(Student, user=request.user)
    enrollment, timetables = selectors.get_timetable_for_student(student)
    is_active_enrollment = bool(enrollment and enrollment.enrollment_status == Enrollment.EnrollmentStatus.ACTIVE)

    days = [day[0] for day in Timetable.Days.choices]
    periods = list(range(1, 9))

    grid_data = {day: {} for day in days}
    for entry in timetables:
        grid_data[entry.day][entry.period_number] = entry

    context = {
        'student': student,
        'enrollment': enrollment,
        'is_active_enrollment': is_active_enrollment,
        'days': days,
        'periods': periods,
        'grid_data': grid_data,
        'has_timetable': timetables.exists(),
    }
    return render(request, 'students/student_timetable.html', context)