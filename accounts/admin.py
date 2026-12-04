from django.contrib import admin
from .models import User, Admin, Teacher, Student, Role
from .services import create_profile_with_user, update_profile_status
from admissions.models import AdmissionRecord 
from admissions.services import create_admission


# ==========================================
# 1. ADMISSION INLINE (For Student Profile)
# ==========================================
class AdmissionRecordInline(admin.StackedInline):
    """
    Inline to manage student admission records directly from the Student profile page.
    """
    model = AdmissionRecord
    extra = 1
    can_delete = False
    
    # Admission number auto-generate hota hai isliye isay readonly rakha hai
    readonly_fields = ('admission_no',)


# ==========================================
# 2. USER ADMIN
# ==========================================
@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """
    Admin interface for managing base User accounts.
    """
    list_display = ('email', 'role', 'is_staff', 'is_superuser', 'created_at', 'is_active')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('email',)
    ordering = ('email',)
    
    # Email aur Role model level par non-editable hain, is liye admin mein bhi readonly hain
    readonly_fields = ('email', 'role', 'created_at','is_active')

    def has_add_permission(self, request):
        # User table se direct naya user banane ki ijazat nahi (yeh profiles ke through banta hai)
        return False


# ==========================================
# 3. SCHOOL ADMIN PROFILE ADMIN
# ==========================================
@admin.register(Admin)
class AdminProfileAdmin(admin.ModelAdmin):
    """
    Admin interface for School Admin profiles.
    """
    list_display = ('full_name', 'phone', 'cnic', 'employment_status', 'address')
    search_fields = ('full_name', 'cnic')
    list_filter = ('employment_status',)
    
   

    def save_model(self, request, obj, form, change):
        """
        Service Layer Integration: Naya admin banne par service call hogi,
        aur status change hone par sync_user_status chalega.
        """
        if not change:  # Creating new profile
            create_profile_with_user(obj, Role.ADMIN,  obj.full_name)
        else:  # Updating existing profile
          
            update_profile_status(obj, obj.employment_status)
            


# ==========================================
# 4. TEACHER PROFILE ADMIN
# ==========================================
@admin.register(Teacher)
class TeacherProfileAdmin(admin.ModelAdmin):
    """
    Admin interface for Teacher profiles.
    """
    list_display = ('first_name', 'last_name', 'designation', 'phone', 'cnic', 'employment_status', 'joining_date')
    search_fields = ('first_name', 'last_name', 'cnic', 'qualification')
    list_filter = ('gender', 'employment_status', 'designation')
    date_hierarchy = 'joining_date'
   
    readonly_fields = ('joining_date',)

    def save_model(self, request, obj, form, change):
        """
        Service Layer Integration for Teachers.
        """
        if not change:
            create_profile_with_user(obj, Role.TEACHER,  obj.first_name + obj.last_name)
        else:
          
            update_profile_status(obj, obj.employment_status)
           


# ==========================================
# 5. STUDENT PROFILE ADMIN
# ==========================================
@admin.register(Student)
class StudentProfileAdmin(admin.ModelAdmin):
    """
    Admin interface for Student profiles with inline admission records.
    """
    list_display = (
        'first_name', 'last_name', 'registration_no', 'father_name', 
        'date_of_birth', 'emergency_phone', 'registration_status', 'gender'
    )
    search_fields = ('first_name', 'last_name', 'registration_no', 'b_form_no')
    list_filter = ('registration_status', 'gender')
 
    

    readonly_fields = ('registration_no',)
    inlines = [AdmissionRecordInline]

    def save_model(self, request, obj, form, change):
        """
        Service Layer Integration for Students (User creation & Status sync).
        """
        if not change:
            create_profile_with_user(obj, Role.STUDENT, obj.first_name + obj.last_name)
        else:
            
            update_profile_status(obj, obj.registration_status)
            

    def save_formset(self, request, form, formset, change):
        """
        CRITICAL: Inline Admission records save karte waqt default Django save 
        ki bajaye hamari custom `create_admission` service call hogi taake 
        proper sequential Admission Number (ADM-YYYY-XXXX) generate ho sakay.
        """
        if formset.model == AdmissionRecord:
            instances = formset.save(commit=False)
            
            # Delete marked objects
            for obj in formset.deleted_objects:
                obj.delete()
                
            # Save or Create new inline instances via Service Layer
            for instance in instances:
                if not instance.pk:  # Naya admission record hai
                    
                    create_admission(
                        student=instance.student,
                        class_level=instance.class_level,
                        admission_date=instance.admission_date,
                        admission_fee=instance.admission_fee,
                        admission_type=instance.admission_type,
                        remarks=instance.remarks
                    )
                else:
                    instance.save()
            formset.save_m2m()
        else:
            super().save_formset(request, form, formset, change)