from django.contrib import admin
from .models import AdmissionRecord
from .services import create_admission

# =====================================================================
# ADMISSION RECORD ADMIN CONFIGURATION
# =====================================================================

@admin.register(AdmissionRecord)
class AdmissionRecordAdmin(admin.ModelAdmin):
    
    # 1. LIST DISPLAY: Admin panel ki main table mein kaun konse columns dikhenge
    list_display = (
        'admission_no',    # System generated ID sab se pehle (left par)
        'student',         # Enrolled hone wale student ka naam
        'class_level',     # Kis class mein admission hua
        'admission_type',  # New, Transfer, ya Re-Admission
        'admission_fee',   # Kitni fee charge hui
        'admission_date',  # Admission kis taareekh ko hua
    )
    
    # 2. LIST FILTER: Right side par filter bar
    list_filter = (
        'admission_type',  
        'class_level',     
        'admission_date'   
    )
    
    # 3. SEARCH FIELDS: Top search bar
    search_fields = (
        'admission_no',        
        'student__first_name', 
        'student__last_name',  
        'student__b_form_no',  
        'remarks'              
    )
    
    # 4. READONLY FIELDS
    readonly_fields = ('admission_no',)
    
    # 5. ORDERING
    ordering = ('-admission_date', '-id') 
    
    # 6. LIST PER PAGE
    list_per_page = 20
    
    # 7. FIELDSETS (approved_by hata diya gaya hai)
    fieldsets = (
        ('System Information', {
            'fields': ('admission_no',),
            'description': 'Yeh section auto-generate hota hai aur isay change nahi kiya ja sakta.'
        }),
        ('Basic Student & Class Info', {
            'fields': ('student', 'class_level', 'admission_type')
        }),
        ('Fee & Date Details', {
            'fields': ('admission_fee', 'admission_date')
        }),
        ('Extra Info', {
            'fields': ('remarks',)
        }),
    )

    def save_model(self, request, obj, form, change):
        """
        Custom service call for creating admission without approved_by field.
        """
        if not change:  # Naya admission record create ho raha hai
            create_admission(
                student=obj.student,
                class_level=obj.class_level,
                admission_date=obj.admission_date,
                admission_fee=obj.admission_fee,
                admission_type=obj.admission_type,
                remarks=obj.remarks
            )
        else:  # Purana record update ho raha hai
            super().save_model(request, obj, form, change)