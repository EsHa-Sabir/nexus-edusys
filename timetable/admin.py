from django.contrib import admin
from .models import Timetable

# ============================================================
# TIMETABLE ADMIN CONFIGURATION
# ============================================================

@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    
    # 1. LIST DISPLAY: Admin panel ki main table mein kya columns dikhenge
    list_display = (
        'get_class_or_group', # Custom method: Ya toh allocation dikhaye ga ya study group
        'day',                # Kis din ka period hai (Monday, Tuesday etc)
        'period_number',          # Period number (1st, 2nd, etc)
        'start_time',         # Class shuru hone ka time
        'end_time'            # Class khatam hone ka time
    )
    
    # 2. LIST FILTER: Right side par easily din aur period filter karne ke liye
    list_filter = (
        'day', 
        'period_number'
    )
    
    # 3. SEARCH FIELDS: Subject ke naam ya group ke naam se period dhoondna
    search_fields = (
        'subject_allocation__subject__subject_name', 
        'study_group__group_name',
        'subject_allocation__teacher__first_name'
    )
    
    # 4. ORDERING: Periods din aur number ke hisaab se tarteeb mein aayenge
    ordering = ('day', 'period_number')
    
    # Custom method to display whether it's a core subject (Subject Allocation) or split subject (Study Group)
    def get_class_or_group(self, obj):
        if obj.subject_allocation:
            return f"Core: {obj.subject_allocation.subject.subject_name} - {obj.subject_allocation.class_section}"
        elif obj.study_group:
            return f"Group: {obj.study_group.group_name} - {obj.study_group.subject.subject_name}"
        return "N/A"
    
    get_class_or_group.short_description = "Class / Study Group"