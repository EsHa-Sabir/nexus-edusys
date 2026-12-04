from django.contrib import admin

from exams.services import calculate_grade
from .models import ExamTerm, ExamResult

# ============================================================
# EXAM TERM ADMIN
# ============================================================
@admin.register(ExamTerm)
class ExamTermAdmin(admin.ModelAdmin):
    
    # 1. LIST DISPLAY: Admin panel par term aur academic year show hoga
    list_display = (
        'term_name',      # e.g., "1st Term", "2nd Term", "Final Term"
        'academic_year'   # e.g., "2026-2027"
    )
    
    # 2. LIST FILTER: Saal ke hisaab se terms filter karne ke liye
    list_filter = (
        'academic_year',
    )
    
    # 3. SEARCH FIELDS: Term ya saal ke naam se search karna
    search_fields = (
        'term_name', 
        'academic_year'
    )
    
    # 4. ORDERING: Naye saal ke terms pehle nazar aayenge
    ordering = ('-academic_year', 'term_name')


# ============================================================
# EXAM RESULT ADMIN
# ============================================================
@admin.register(ExamResult)
class ExamResultAdmin(admin.ModelAdmin):
    
    # 1. LIST DISPLAY: Main table mein bache ka naam, term, subject, marks aur grade dikhega
    list_display = (
        'enrollment',      # Student ka enrollment record (Name & Roll No)
        'term',            # Kis term ka result hai
        'subject',         # Kis subject ka result hai
        'obtained_marks',  # Kitne marks aaye
        'total_marks',     # Kul marks kitne thay
        'grade',           # Grade (e.g., A+, B, C)
        'remarks' ,
        'result_status'    # Result Status (Present/Absent)
    )
    
    # 2. LIST FILTER: Right bar se term, subject, grade aur saal filter karna
    list_filter = (
        'term__academic_year', # Cross-model filter (Term ke zariye academic year)
        'term', 
        'subject', 
        'grade'
    )
    
    # 3. SEARCH FIELDS: Bache ke naam, roll number ya subject se result dhoondna
    search_fields = (
        'enrollment__student__first_name', 
        'enrollment__student__last_name',
        'enrollment__roll_no',
        'subject__subject_name',
        'enrollment__class_section__class_level__class_name',
    )
    
    # 4. ORDERING: Latest results aur enrollment wise list tarteeb dena
    ordering = ('-term', 'enrollment')
    
    # 5. LIST EDITABLE: Admin bahir table se hi marks, grade aur remarks edit/enter kar sake
    list_editable = (
        'obtained_marks', 
        'total_marks', 
        'remarks'
    )
    
    readonly_fields = ('grade',)
    
    
    def save_model(self, request, obj, form, change):
        if obj.obtained_marks is not None and obj.total_marks is not None:
            # Sirf grade calculate karke mojooda object (obj) ko assign kar diya
            obj.grade = calculate_grade(obj.obtained_marks, obj.total_marks)   
        
        # Phir Django ko bola ke ab isay save kar do (Indentation back ki hai)
        super().save_model(request, obj, form, change)