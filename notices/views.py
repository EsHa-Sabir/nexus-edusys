from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render

from academics.models import Class, ClassSection
from accounts.decorators import role_required
from accounts.models import Role, Student, Teacher

from .forms import NoticeForm
from .models import Notice
from .selectors import get_all_notices_for_admin, get_notices_sent_by_teacher
from .services import create_notice, delete_notice, update_notice


# ==============================================================================
# SECTION 1: ADMIN NOTICE MANAGEMENT VIEWS
# ==============================================================================

@role_required(allowed_roles=['ADMIN'])
def notice_list_create_view(request):
    """
    Renders the administrative notice management dashboard, handles new notice
    creation via POST requests, and provides selection context for target groups.
    """
    notices = get_all_notices_for_admin()

    if request.method == 'POST':
        form = NoticeForm(request.POST)
        if form.is_valid():
            create_notice(
                sender=request.user,
                title=form.cleaned_data['title'],
                message=form.cleaned_data['message'],
                priority=form.cleaned_data['priority'],
                target_type=form.cleaned_data['target_type'],
                target_id=form.cleaned_data.get('target_id')
            )
            messages.success(request, "Notice sent successfully.")
            return redirect('notice_manage')
        else:
            messages.error(request, "There is an error in the form. Please check the inputs and try again.")
    else:
        form = NoticeForm()

    context = {
        'notices': notices,
        'form': form,
        'classes': Class.objects.all(),
        'sections': ClassSection.objects.all(),
        'teachers': Teacher.objects.exclude(employment_status__in=['Resigned', 'Terminated']),
        'students': Student.objects.filter(registration_status='Active'),
    }
    return render(request, 'notices/notice_manage.html', context)


@role_required(allowed_roles=['ADMIN'])
def notice_edit_view(request, pk):
    """
    Handles updating an existing notice and re-populates initial distribution
    target fields for inline editing.
    """
    notice = get_object_or_404(get_all_notices_for_admin(), pk=pk)
    distribution = notice.distributions.first()

    if request.method == 'POST':
        form = NoticeForm(request.POST, instance=notice)
        if form.is_valid():
            update_notice(
                notice=notice,
                title=form.cleaned_data['title'],
                message=form.cleaned_data['message'],
                priority=form.cleaned_data['priority'],
                target_type=form.cleaned_data['target_type'],
                target_id=form.cleaned_data.get('target_id')
            )
            messages.success(request, "Notice updated successfully.")
            return redirect('notice_manage')
    else:
        initial_data = {}
        if distribution:
            initial_data['target_type'] = distribution.target_type
            initial_data['target_id'] = distribution.target_id
        form = NoticeForm(instance=notice, initial=initial_data)

    context = {
        'form': form,
        'notice': notice,
        'classes': Class.objects.all(),
        'sections': ClassSection.objects.all(),
        'teachers': Teacher.objects.filter(employment_status='Permanent'),
        'students': Student.objects.filter(registration_status='Active'),
    }
    return render(request, 'notices/notice_edit.html', context)


@role_required(allowed_roles=['ADMIN'])
def notice_delete_view(request, pk):
    """
    Deletes a specified notice record upon POST submission and redirects back to the notice dashboard.
    """
    notice = get_object_or_404(Notice, pk=pk)
    if request.method == 'POST':
        delete_notice(notice=notice)
        messages.success(request, "Notice deleted successfully.")
    return redirect('notice_manage')


# ==============================================================================
# SECTION 2: TEACHER NOTICE MANAGEMENT VIEWS
# ==============================================================================

@role_required(allowed_roles=[Role.TEACHER])
def teacher_notice_manage_view(request):
    """
    Renders the teacher's notice management dashboard and handles new notice creation.
    """
    teacher = getattr(request.user, 'teacher_profile', None)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('teacher_dashboard')

    sent_notices = get_notices_sent_by_teacher(request.user)

    taught_section_ids = list(teacher.subject_allocations.values_list('class_section_id', flat=True))

    try:
        if teacher.managed_class:
            taught_section_ids.append(teacher.managed_class.id)
    except Exception:
        pass

    sections = ClassSection.objects.filter(id__in=taught_section_ids).select_related('class_level', 'section')
    students = Student.objects.filter(
        enrollments__class_section_id__in=taught_section_ids,
        registration_status='Active'
    ).distinct()

    if request.method == 'POST':
        form = NoticeForm(request.POST)
        if form.is_valid():
            create_notice(
                sender=request.user,
                title=form.cleaned_data['title'],
                message=form.cleaned_data['message'],
                priority=form.cleaned_data['priority'],
                target_type=form.cleaned_data['target_type'],
                target_id=form.cleaned_data.get('target_id')
            )
            messages.success(request, "Notice broadcasted successfully!")
            return redirect('teacher_notices')
        else:
            messages.error(request, "Please fix the errors in the form.")
    else:
        form = NoticeForm()

    context = {
        'form': form,
        'sent_notices': sent_notices,
        'sections': sections,
        'students': students,
    }
    return render(request, 'notices/teacher_notices.html', context)


@role_required(allowed_roles=[Role.TEACHER])
def teacher_notice_edit_view(request, pk):
    """
    Allows a teacher to edit a notice they previously sent.
    """
    notice = get_object_or_404(Notice, pk=pk, sender=request.user)
    distribution = notice.distributions.first()

    teacher = getattr(request.user, 'teacher_profile', None)
    taught_section_ids = list(teacher.subject_allocations.values_list('class_section_id', flat=True))

    try:
        if teacher.managed_class:
            taught_section_ids.append(teacher.managed_class.id)
    except Exception:
        pass

    sections = ClassSection.objects.filter(id__in=taught_section_ids).select_related('class_level', 'section')
    students = Student.objects.filter(
        enrollments__class_section_id__in=taught_section_ids,
        registration_status='Active'
    ).distinct()

    if request.method == 'POST':
        form = NoticeForm(request.POST, instance=notice)
        if form.is_valid():
            update_notice(
                notice=notice,
                title=form.cleaned_data['title'],
                message=form.cleaned_data['message'],
                priority=form.cleaned_data['priority'],
                target_type=form.cleaned_data['target_type'],
                target_id=form.cleaned_data.get('target_id')
            )
            messages.success(request, "Notice updated successfully.")
            return redirect('teacher_notices')
    else:
        initial_data = {}
        if distribution:
            initial_data['target_type'] = distribution.target_type
            initial_data['target_id'] = distribution.target_id
        form = NoticeForm(instance=notice, initial=initial_data)

    context = {
        'form': form,
        'notice': notice,
        'sections': sections,
        'students': students,
    }
    return render(request, 'notices/teacher_notice_edit.html', context)


@role_required(allowed_roles=[Role.TEACHER])
def teacher_notice_delete_view(request, pk):
    """
    Allows a teacher to delete a notice they sent.
    """
    notice = get_object_or_404(Notice, pk=pk, sender=request.user)
    if request.method == 'POST':
        delete_notice(notice=notice)
        messages.success(request, "Notice deleted successfully.")
    return redirect('teacher_notices')



from .selectors import get_all_notices_for_admin, get_notices_for_user, get_notices_sent_by_teacher


# ==============================================================================
# SECTION 3: STUDENT NOTICE BOARD VIEW
# ==============================================================================

@role_required(allowed_roles=[Role.STUDENT])
def student_notice_board_view(request):
    """
    Displays all targeted notices (School-wide, All Students, Class, Section,
    and Student-specific) for the logged-in student with priority filtering.
    """
    notices = get_notices_for_user(request.user).select_related('sender').prefetch_related('distributions')

    priority_filter = request.GET.get('priority')
    search_query = request.GET.get('q')

    if priority_filter:
        notices = notices.filter(priority=priority_filter)
    if search_query:
        notices = notices.filter(title__icontains=search_query)

    context = {
        'notices': notices,
        'selected_priority': priority_filter,
        'search_query': search_query or '',
    }
    return render(request, 'notices/student_notices.html', context)