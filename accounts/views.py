from django.contrib import messages
from django.contrib.auth import logout, update_session_auth_hash
from django.contrib.auth.forms import PasswordChangeForm
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render

from academics.models import ClassSection
from accounts.decorators import role_required
from accounts.forms import (
    AdminManagementForm,
    AdminProfileForm,
    LoginForm,
    StudentSelfProfileForm,
    TeacherForm,
    UserImageForm,
    TeacherProfileForm,
)
from accounts.models import Admin, Role, Student, Teacher
from accounts.services import (
    authenticate_and_login,
    create_profile_with_user,
    get_dashboard_redirect_url,
    update_profile_status,
    remove_teacher_profile_image_service,
    update_teacher_profile_service,
)

from .selectors import (
    get_admin_list, 
    get_class_active_students, 
    get_teacher_list, 
    get_teacher_managed_class, 
    get_teacher_profile, 
    get_active_academic_year, 
    get_teacher_regular_allocations, 
    get_teacher_study_groups
)
from .services import get_admin_dashboard_context, get_student_dashboard_context, get_teacher_dashboard_context, remove_student_profile_image_service, update_student_profile_service


# ==============================================================================
# SECTION 1: AUTHENTICATION & DASHBOARD VIEWS
# Handles user login, session termination, and role-based dashboard routing[cite: 29].
# ==============================================================================

def login_view(request):
    """
    Handles user login requests. Redirects authenticated non-superuser users 
    to their respective dashboards, or processes login credentials via form submission[cite: 29].
    """
    # Redirect already authenticated users to their correct dashboard route[cite: 29]
    if request.user.is_authenticated:
        if not request.user.is_superuser:
            return redirect(get_dashboard_redirect_url(request.user))
    
    # Process login form submission via POST method[cite: 29]
    if request.method == "POST":
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
        
            # Authenticate credentials and establish user session[cite: 29]
            user = authenticate_and_login(request, email, password)
            if user:
                return redirect(get_dashboard_redirect_url(user))
            else:
                messages.error(request, "Invalid email or password.")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        # Initialize an empty login form for GET requests[cite: 29]
        form = LoginForm()
        
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    """
    Terminates the active user session and redirects to the login page[cite: 29].
    """
    logout(request)  # Clears the Django session from the database and browser cookies[cite: 29]
    return redirect('login')  # Redirects back to the login page post-logout[cite: 29]


@role_required(allowed_roles=[Role.ADMIN, Role.SUPERADMIN])
def admin_dashboard(request):
    """
    Renders the dynamic professional administrative dashboard view 
    with aggregated institutional context metrics[cite: 29].
    """
    context = get_admin_dashboard_context()
    return render(request, 'dashboards/admin_dashboard.html', context)




# ==============================================================================
# SECTION 2: TEACHER MANAGEMENT VIEWS
# Handles listing, adding, editing, and deleting academic teaching staff[cite: 29].
# ==============================================================================

@role_required(allowed_roles=[Role.ADMIN])
def teacher_list_view(request):
    """
    Lists and filters teacher records with support for search parameters,
    status filtering, gender segmentation, pagination, and bulk deletions[cite: 29].
    """
    # Handle bulk deletion actions submitted via POST requests[cite: 29]
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_teachers')
        if selected_ids:
            teachers_to_delete = Teacher.objects.filter(id__in=selected_ids)
            for teacher in teachers_to_delete:
                if teacher.user:
                    teacher.user.delete()
                else:
                    teacher.delete()
            messages.success(request, "Selected teachers and their accounts have been deleted successfully.")
        else:
            messages.warning(request, "No teachers selected for deletion.")
        return redirect('teacher_list')

    # Extract query parameters for search and filtering[cite: 29]
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    gender_filter = request.GET.get('gender', '')

    # Fetch filtered queryset using dedicated selector function[cite: 29]
    teachers_qs = get_teacher_list(
        search_query=search_query, 
        status_filter=status_filter, 
        gender_filter=gender_filter
    )

    # Paginate teacher records (10 records per page)[cite: 29]
    paginator = Paginator(teachers_qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'gender_filter': gender_filter,
    }
    return render(request, 'teachers/teacher_list.html', context)


@role_required(allowed_roles=[Role.ADMIN])
def add_teacher_view(request):
    """
    Handles the provisioning of a new teacher profile and linked user account[cite: 29].
    """
    if request.method == 'POST':
        form = TeacherForm(request.POST)
        if form.is_valid():
            try:
                teacher = form.save(commit=False)
                
                # Create the core user account and teacher profile simultaneously via service layer[cite: 29]
                new_teacher_profile = create_profile_with_user(
                    profile_instance=teacher, 
                    role=Role.TEACHER, 
                    password='TeacherPassword123'
                )
                
                # Check for inactive employment statuses and deactivate the associated user account accordingly[cite: 29]
                inactive_statuses = [Teacher.EmploymentStatus.RESIGNED, Teacher.EmploymentStatus.TERMINATED]
                if hasattr(Teacher.EmploymentStatus, 'RETIRED'):
                    inactive_statuses.append(Teacher.EmploymentStatus.RETIRED)
                
                if new_teacher_profile.employment_status in inactive_statuses:
                    new_teacher_profile.user.is_active = False
                    new_teacher_profile.user.save(update_fields=['is_active'])

                messages.success(request, f"Teacher {new_teacher_profile.first_name} added successfully!")
                return redirect('teacher_list')
                
            except Exception as e:
                messages.error(request, f"System Error during teacher creation: {str(e)}")
        else:
            messages.error(request, "Please correct the form errors below.")
    else:
        form = TeacherForm()
    
    return render(request, 'teachers/teacher_form.html', {'form': form, 'action': 'Add'})


@role_required(allowed_roles=[Role.ADMIN])
def teacher_edit_view(request, pk):
    """
    Handles updates to an existing teacher record and synchronizes status changes[cite: 29].
    """
    teacher = get_object_or_404(Teacher, pk=pk)
    if request.method == 'POST':
        form = TeacherForm(request.POST, instance=teacher)
        if form.is_valid():
            new_status = form.cleaned_data.get('employment_status')
            # Use profile status update service to synchronize employment status and user active flags before saving[cite: 29]
            teacher = form.save(commit=False)
            update_profile_status(teacher, new_status)
            messages.success(request, f"Teacher {teacher.first_name}'s record updated successfully!")
            return redirect('teacher_list')
    else:
        form = TeacherForm(instance=teacher)
        
    return render(request, 'teachers/teacher_form.html', {'form': form, 'action': 'Edit', 'teacher': teacher})


@role_required(allowed_roles=[Role.ADMIN])
def teacher_delete_view(request, pk):
    """
    Permanently deletes a teacher profile and its corresponding user account[cite: 29].
    """
    teacher = get_object_or_404(Teacher, pk=pk)
    if teacher.user:
        teacher.user.delete()  # Cascade deletion will automatically remove the related teacher profile record[cite: 29]
    else:
        teacher.delete()
    messages.success(request, "Teacher deleted successfully.")
    return redirect('teacher_list')


# ==============================================================================
# SECTION 3: ADMINISTRATOR PROFILE & MANAGEMENT VIEWS
# Manages administrative accounts, profiles, listings, and security constraints[cite: 29].
# ==============================================================================

@role_required(allowed_roles=[Role.ADMIN])
def admin_profile_view(request):
    """
    Manages the profile details and avatar image settings for the currently logged-in administrator[cite: 29].
    """
    user = request.user
    
    try:
        admin_profile = user.admin_profile
    except Admin.DoesNotExist:
        messages.error(request, "Admin profile not found.")
        return redirect('admin_dashboard')

    if request.method == 'POST':
        # Handle requests to remove the existing profile photograph[cite: 29]
        if 'remove_photo' in request.POST:
            if user.profile_image:
                user.profile_image.delete(save=True) 
                messages.success(request, "Profile picture deleted successfully.")
            return redirect('admin_profile')

        # Handle unified form submissions containing both text profile fields and user image uploads[cite: 29]
        admin_form = AdminProfileForm(request.POST, instance=admin_profile)
        user_form = UserImageForm(request.POST, request.FILES, instance=user)

        if admin_form.is_valid() and user_form.is_valid():
            admin_form.save()
            user_form.save()
            messages.success(request, "Profile updated successfully!")
            return redirect('admin_profile')
        else:
            messages.error(request, "Please correct the errors in the form.")
    else:
        admin_form = AdminProfileForm(instance=admin_profile)
        user_form = UserImageForm(instance=user)

    context = {
        'admin_form': admin_form,
        'user_form': user_form,
        'admin_profile': admin_profile,
    }
    return render(request, 'accounts/admin_profile.html', context)


@role_required(allowed_roles=[Role.ADMIN])
def admin_list_view(request):
    """
    Retrieves and displays a paginated list of all system administrators 
    with optional filtering capabilities[cite: 29].
    """
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')

    admins_qs = get_admin_list(search_query=search_query, status_filter=status_filter)
    
    paginator = Paginator(admins_qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
    }
    return render(request, 'admin/admin_list.html', context)


@role_required(allowed_roles=[Role.ADMIN])
def add_admin_view(request):
    """
    Provisions a new administrator profile and associated system account credentials[cite: 29].
    """
    if request.method == 'POST':
        form = AdminManagementForm(request.POST)
        if form.is_valid():
            try:
                admin_instance = form.save(commit=False)
                
                # Invoke the profile creation service helper defined in services.py[cite: 29]
                new_admin_profile = create_profile_with_user(
                    profile_instance=admin_instance, 
                    role=Role.ADMIN, 
                    password='AdminPassword123'  # Sets the default secure initialization password[cite: 29]
                )
                
                # Manage active status configuration flags[cite: 29]
                if new_admin_profile.employment_status != Admin.EmploymentStatus.ACTIVE:
                    new_admin_profile.user.is_active = False
                    new_admin_profile.user.save(update_fields=['is_active'])

                messages.success(request, f"Admin {new_admin_profile.full_name} added successfully!")
                return redirect('admin_list')  # Fixed redirect URL name[cite: 29]
                
            except Exception as e:
                messages.error(request, f"Error: {str(e)}")
        else:
            # Display form-level and model clean validation errors[cite: 29]
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{error}")
    else:
        form = AdminManagementForm()
    
    return render(request, 'admin/admin_form.html', {'form': form, 'action': 'Add'})


@role_required(allowed_roles=[Role.ADMIN])
def edit_admin_view(request, pk):
    """
    Updates details for an existing administrator profile.
    Catches model validation constraints and displays user-friendly error alerts[cite: 29].
    """
    admin_obj = get_object_or_404(Admin, pk=pk)
    
    if request.method == 'POST':
        form = AdminManagementForm(request.POST, instance=admin_obj)
        if form.is_valid():
            try:
                new_status = form.cleaned_data.get('employment_status')
                admin_instance = form.save(commit=False)
                
                # Sync status updates and account activity flags using the profile status service[cite: 29]
                update_profile_status(admin_instance, new_status)
                
                messages.success(request, f"Admin {admin_instance.full_name} updated successfully!")
                return redirect('admin_list')  # Fixed redirect URL name[cite: 29]
            except ValidationError as e:
                error_msg = e.messages[0] if hasattr(e, 'messages') else str(e)
                messages.error(request, error_msg)
            except Exception as e:
                messages.error(request, f"Update Failed: {str(e)}")
        else:
            # Extract and push validation errors raised during form.is_valid() to UI messages[cite: 29]
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{error}")
    else:
        form = AdminManagementForm(instance=admin_obj)
        
    return render(request, 'admin/admin_form.html', {'form': form, 'action': 'Edit', 'admin': admin_obj})


@role_required(allowed_roles=[Role.ADMIN])
def delete_admin_view(request, pk):
    """
    Deletes an administrator profile safely, triggering model-level safety checks 
    to prevent removing the final active administrator account[cite: 29].
    """
    admin_obj = get_object_or_404(Admin, pk=pk)
    try:
        user = admin_obj.user
        
        # Execute deletion on Admin instance first to run model-level delete guard[cite: 29]
        admin_obj.delete()
        
        # Remove linked user account if profile deletion succeeds[cite: 29]
        if user:
            user.delete()
            
        messages.success(request, "Admin deleted successfully.")
    except ValidationError as e:
        # Catch and display model-level ValidationError cleanly[cite: 29]
        error_msg = e.messages[0] if hasattr(e, 'messages') else str(e)
        messages.error(request, error_msg)
    except Exception as e:
        messages.error(request, f"Deletion Failed: {str(e)}")
        
    return redirect('admin_list')  # Fixed redirect URL name[cite: 29]


# ==============================================================================
# SECTION 4: SECURITY SETTINGS & PASSWORD MANAGEMENT VIEWS
# Handles user security preferences and secure password updates[cite: 29].
# ==============================================================================

@role_required(allowed_roles=[Role.ADMIN])
def security_settings_view(request):
    """
    Allows authenticated users of any role to update their password securely 
    without causing an active session invalidation[cite: 29].
    """
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            # Update session authentication hash to prevent the user from being logged out automatically[cite: 29]
            update_session_auth_hash(request, user)
            messages.success(request, 'Your password has been updated successfully!')
            
            # Route the user back to their respective dashboard based on role permissions[cite: 29]
            if user.role == Role.ADMIN or user.role == Role.SUPERADMIN:
                return redirect('admin_dashboard')
            else:
                return redirect('login')  # Fallback redirect or alternative dashboard route[cite: 29]
        else:
            messages.error(request, 'Please correct the errors present in the form.')
    else:
        form = PasswordChangeForm(request.user)
    
    return render(request, 'accounts/security_settings.html', {'form': form})


# ==============================================================================
# SECTION 5: TEACHER PORTAL & ACADEMIC MANAGEMENT VIEWS
# Specialized views for teacher dashboards, assigned classes, and student listings[cite: 29].
# ==============================================================================

@role_required(allowed_roles=[Role.TEACHER])
def teacher_dashboard(request):
    """
    Renders the primary dashboard view for teachers[cite: 29].
    """
    teacher = getattr(request.user, 'teacher_profile', None)
    context_data = get_teacher_dashboard_context(teacher)
    
    context = {
        'teacher': teacher,
        **context_data
    }
    return render(request, 'dashboards/teacher_dashboard.html', context)


@role_required(allowed_roles=[Role.TEACHER])
def teacher_class_students_view(request, class_section_id):
    """
    Renders active enrolled students list with smart back-navigation URL[cite: 29].
    """
    teacher = getattr(request.user, 'teacher_profile', None)
    active_year = get_active_academic_year()
    class_section = get_object_or_404(ClassSection, id=class_section_id)
    
    active_students = get_class_active_students(class_section, active_year)
    
    # Determine dynamic back navigation target[cite: 29]
    referer = request.META.get('HTTP_REFERER', '')
    if 'assigned-classes' in referer:
        back_url = 'teacher_assigned_classes'
        back_label = 'Back to Assigned Classes'
    else:
        back_url = 'teacher_dashboard'
        back_label = 'Back to Dashboard'

    context = {
        'teacher': teacher,
        'class_section': class_section,
        'active_students': active_students,
        'active_year': active_year,
        'back_url': back_url,
        'back_label': back_label,
    }
    return render(request, 'teachers/teacher_students_list.html', context)


@role_required(allowed_roles=[Role.TEACHER])
def teacher_profile(request):
    """
    Manages teacher profile updates and avatar media files using services and selectors[cite: 29].
    """
    teacher = get_teacher_profile(request.user)
    
    if request.method == 'POST':
        if 'remove_photo' in request.POST:
            success, message = remove_teacher_profile_image_service(request.user)
            if success:
                messages.success(request, message)
            else:
                messages.warning(request, message)
            return redirect('teacher_profile')

        success, message = update_teacher_profile_service(
            user=request.user,
            teacher=teacher,
            post_data=request.POST,
            files_data=request.FILES
        )
        
        if success:
            messages.success(request, message)
            return redirect('teacher_profile')
        else:
            messages.error(request, message)
            user_form = UserImageForm(request.POST, request.FILES, instance=request.user)
            teacher_form = TeacherProfileForm(request.POST, instance=teacher)
    else:
        user_form = UserImageForm(instance=request.user)
        teacher_form = TeacherProfileForm(instance=teacher)

    context = {
        'teacher': teacher,
        'user_form': user_form,
        'teacher_form': teacher_form,
    }
    return render(request, 'accounts/teacher_profile.html', context)


@role_required(allowed_roles=[Role.TEACHER])
def teacher_assigned_classes_view(request):
    """
    Renders a dedicated page for teachers to view all their assigned classes,
    subjects, study groups, and class teacher in-charge status[cite: 29].
    """
    teacher = getattr(request.user, 'teacher_profile', None)
    if not teacher:
        messages.error(request, "Teacher profile not found.")
        return redirect('teacher_dashboard')

    active_year = get_active_academic_year()
    class_incharge = get_teacher_managed_class(teacher)
    regular_allocations = get_teacher_regular_allocations(teacher)
    study_groups = get_teacher_study_groups(teacher)
    
    total_assigned = regular_allocations.count() + study_groups.count()

    context = {
        'teacher': teacher,
        'active_year': active_year,
        'class_incharge': class_incharge,
        'regular_allocations': regular_allocations,
        'study_groups': study_groups,
        'total_assigned_subjects': total_assigned,
    }
    return render(request, 'teachers/teacher_assigned_classes.html', context)


@role_required([Role.STUDENT])
def student_profile_view(request):
    """
    Renders and processes the student's personal profile page, allowing updates
    to contact details and profile picture management.
    """
    student = get_object_or_404(Student, user=request.user)
    active_enrollment = student.enrollments.filter(academic_year__is_active=True).select_related(
        'class_section__class_level', 'class_section__section', 'academic_year'
    ).first()

    if request.method == 'POST':
        if 'remove_photo' in request.POST:
            success, msg = remove_student_profile_image_service(request.user)
            if success:
                messages.success(request, msg)
            else:
                messages.warning(request, msg)
            return redirect('student_profile')

        success, msg = update_student_profile_service(request.user, student, request.POST, request.FILES)
        if success:
            messages.success(request, msg)
            return redirect('student_profile')
        else:
            messages.error(request, msg)
            user_form = UserImageForm(request.POST, request.FILES, instance=request.user)
            student_form = StudentSelfProfileForm(request.POST, instance=student)
    else:
        user_form = UserImageForm(instance=request.user)
        student_form = StudentSelfProfileForm(instance=student)

    context = {
        'student': student,
        'active_enrollment': active_enrollment,
        'user_form': user_form,
        'student_form': student_form,
    }
    return render(request, 'accounts/student_profile.html', context)








# views.py
@role_required([Role.STUDENT])
def student_dashboard_view(request):
    """Renders the student dashboard with subjects, attendance, quizzes, and notices."""
    student = get_object_or_404(Student, user=request.user)
    context = get_student_dashboard_context(student)
    return render(request, 'dashboards/student_dashboard.html', context)