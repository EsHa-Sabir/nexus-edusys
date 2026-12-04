from django.contrib import admin
from .models import Attendance

# ============================================================
# ATTENDANCE ADMIN CONFIGURATION
# ============================================================

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    
    # 1. LIST DISPLAY: Main table mein kya columns dikhenge
    list_display = (
        'enrollment',    # Bache ka enrollment record (Name & Roll No)
        'date',          # Haziri ki taareekh (Date)
        'status'         # Status: Present, Absent, Late, ya Leave
    )
    
    # 2. LIST FILTER: Right bar se haziri aur date ke hisaab se filtering
    list_filter = (
        'status',        # Absent / Present bacho ko alag alag dekhne ke liye
        'date'           # Specific din ya mahine ki attendance dekhne ke liye
    )
    
    # 3. SEARCH FIELDS: Student ke naam ya roll number se search karna
    search_fields = (
        'enrollment__student__first_name', 
        'enrollment__student__last_name',
        'enrollment__roll_no'
    )
    
    # 4. ORDERING: Sab se taaza tareen haziri (latest date) sab se upar show ho
    ordering = ('-date',)
    
    # 5. LIST EDITABLE: Admin bahir table se hi status change kar sake
    list_editable = ('status',)
    
    # 6. DATE HIERARCHY: Top bar par Year -> Month -> Day ki navigation bar ban jayegi
    date_hierarchy = 'date'