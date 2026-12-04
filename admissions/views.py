from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required
from accounts.forms import StudentProfileForm
from accounts.models import Role, Student
from accounts.selectors import get_student_list
from accounts.services import create_profile_with_user, update_profile_status
from admissions.forms import AdmissionForm
from admissions.services import create_admission


# ==============================================================================
# SECTION 1: STUDENT ADMISSION MANAGEMENT
# Handles new student profile creation, user account provisioning, and admission records.
# ==============================================================================

@role_required(allowed_roles=[Role.ADMIN])
@transaction.atomic  
def add_new_student_admission(request):
    """
    Handles student admission requests. Processes student profiles, generates automatic 
    secure credentials, manages historical status flags, and creates admission records.
    """
    if request.method == 'GET':
        student_form = StudentProfileForm()
        admission_form = AdmissionForm()
        return render(request, 'students/student_form.html', {
            'student_form': student_form,
            'admission_form': admission_form
        })

    if request.method == 'POST':
        student_form = StudentProfileForm(request.POST)
        admission_form = AdmissionForm(request.POST)

        if student_form.is_valid() and admission_form.is_valid():
            try:
                # 1. Initialize student profile instance without committing to database yet[cite: 14]
                student_instance = student_form.save(commit=False)
                
                # Generate a structured default password using the student's cleaned first name[cite: 14]
                first_name_clean = student_instance.first_name.strip().lower().replace(" ", "")
                auto_password = f"{first_name_clean}@123"

                # 2. Provision core authentication user account and student profile[cite: 14]
                new_student_profile = create_profile_with_user(
                    profile_instance=student_instance,
                    role=Role.STUDENT,
                    password=auto_password
                )

                # 3. Handle historical status accounts (e.g., Left or Graduated students)[cite: 14]
                inactive_statuses = [Student.RegistrationStatus.LEFT, Student.RegistrationStatus.GRADUATED]
                if new_student_profile.registration_status in inactive_statuses:
                    new_student_profile.user.is_active = False
                    new_student_profile.user.save(update_fields=['is_active'])

                # 4. Extract cleaned admission form data[cite: 14]
                class_level = admission_form.cleaned_data.get('class_level')
                admission_date = admission_form.cleaned_data.get('admission_date')
                admission_fee = admission_form.cleaned_data.get('admission_fee')
                admission_type = admission_form.cleaned_data.get('admission_type')
                remarks = admission_form.cleaned_data.get('remarks', '')

                # 5. Invoke admission service to create the student admission record[cite: 14]
                create_admission(
                    student=new_student_profile,
                    class_level=class_level,
                    admission_date=admission_date,
                    admission_fee=admission_fee,
                    admission_type=admission_type,
                    remarks=remarks
                )

                # 6. Flash success notification and redirect to student list[cite: 14]
                messages.success(request, f"Admission successful! Student Default Password: {auto_password}")
                return redirect('student_list')

            except Exception as e:
                messages.error(request, f"System Error during admission: {str(e)}")
        else:
            messages.error(request, "Please correct the form errors below.")

        return render(request, 'students/student_form.html', {
            'student_form': student_form,
            'admission_form': admission_form
        })


# ==============================================================================
# SECTION 2: STUDENT LISTING & BULK MANAGEMENT
# Handles searching, filtering, pagination, and bulk deletion of student accounts.
# ==============================================================================

@role_required(allowed_roles=[Role.ADMIN])
def student_list_view(request):
    """
    Retrieves and displays a filtered, paginated list of student records 
    with support for bulk deletion operations.
    """
    # Handle bulk deletion actions submitted via POST requests[cite: 14]
    if request.method == 'POST' and 'bulk_delete' in request.POST:
        selected_ids = request.POST.getlist('selected_students')
        if selected_ids:
            students_to_delete = Student.objects.filter(id__in=selected_ids)
            for student in students_to_delete:
                if student.user:
                    student.user.delete() 
                else:
                    student.delete()
            messages.success(request, "Selected students and their records have been deleted successfully.")
        else:
            messages.warning(request, "No students selected for deletion.")
        return redirect('student_list')

    # Capture filter parameters and search queries from GET request[cite: 14]
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    admission_type_filter = request.GET.get('admission_type', '')
    gender_filter = request.GET.get('gender', '')

    # Fetch filtered student queryset using custom selector function[cite: 14]
    students_qs = get_student_list(
        search_query=search_query, 
        status_filter=status_filter, 
        admission_type_filter=admission_type_filter,
        gender_filter=gender_filter
    )

    # Paginate student records (10 records per page)[cite: 14]
    paginator = Paginator(students_qs, 10) 
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'admission_type_filter': admission_type_filter,
        'gender_filter': gender_filter,
    }
    return render(request, 'students/student_list.html', context)


# ==============================================================================
# SECTION 3: STUDENT PROFILE & ADMISSION UPDATES
# Handles updating student demographic and latest admission record details.
# ==============================================================================

@role_required(allowed_roles=[Role.ADMIN])
def student_update_view(request, student_id):
    """
    Handles updating student profile information and their latest admission record.
    """
    student = get_object_or_404(Student, pk=student_id)
    latest_admission = student.admissions.first()

    if request.method == 'POST':
        student_form = StudentProfileForm(request.POST, instance=student)
        admission_form = AdmissionForm(request.POST, instance=latest_admission)

        if student_form.is_valid() and admission_form.is_valid():
            
            # 1. Save student instance without immediate database commit[cite: 14]
            student_instance = student_form.save(commit=False)
            
            # 2. Extract registration status from validated form data[cite: 14]
            new_status = student_form.cleaned_data.get('registration_status')
            
            # 3. Synchronize profile status and user activity flags via service helper[cite: 14]
            if new_status:
                update_profile_status(student_instance, new_status)
            else:
                student_instance.save()

            # Save admission form changes if an admission record exists[cite: 14]
            if latest_admission:
                admission_form.save()
                
            messages.success(request, "Student details updated successfully.")
            return redirect('student_list')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        student_form = StudentProfileForm(instance=student)
        admission_form = AdmissionForm(instance=latest_admission)

    return render(request, 'students/student_form.html', {
        'student_form': student_form,
        'admission_form': admission_form,
        'student': student
    })
    

# ==============================================================================
# SECTION 4: STUDENT DELETION
# Safely removes student profile records and associated user credentials.
# ==============================================================================

@role_required(allowed_roles=[Role.ADMIN])
def student_delete_view(request, student_id):
    """
    Safely deletes a single student record and cascading user account.
    """
    student = get_object_or_404(Student, pk=student_id)
    if student.user:
        student.user.delete()
    else:
        student.delete()
    messages.success(request, "Student record deleted successfully.")
    return redirect('student_list')