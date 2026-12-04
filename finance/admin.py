from django.contrib import admin
from .models import StudentFee, TeacherSalary

# ============================================================
# STUDENT FEE ADMIN
# ============================================================
@admin.register(StudentFee)
class StudentFeeAdmin(admin.ModelAdmin):
    
    # 1. LIST DISPLAY: Admin panel ki main table mein kya columns dikhenge
    list_display = (
        'enrollment',    # Bache ka enrollment record
        'fee_month',     # Kis mahine ki fee hai
        'amount',        # Fee kitni hai
        'status',        # Paid, Unpaid, ya Late (Yeh Rule 17 ke liye check hoga)
        'due_date',      # Aakhri taareekh
        'payment_date'   # Kis din jama karwai
    )
    
    # 2. LIST FILTER: Right side par fast filtering ke options
    list_filter = (
        'status',        # Sirf "Unpaid" walon ko filter karne ke liye
        'fee_month',     # Specific month (e.g., March ki fee) dekhne ke liye
    )
    
    # 3. SEARCH FIELDS: Search bar mein naam ya roll no. se bachon ki fee nikalna
    # Note: 'enrollment__student__first_name' ERD ke mutabiq cross-model search karega
    search_fields = (
        'enrollment__student__first_name', 
        'enrollment__student__last_name',
        'enrollment__roll_no'
    )
    
    # 4. ORDERING: Jo nayi due dates hain wo list mein sab se upar aayengi
    ordering = ('-due_date',)
    
    # 5. LIST EDITABLE: Admin bahir table se hi 'status' ko Paid/Unpaid kar sake bina form khole
    list_editable = ('status', 'payment_date')


# ============================================================
# TEACHER SALARY ADMIN
# ============================================================
@admin.register(TeacherSalary)
class TeacherSalaryAdmin(admin.ModelAdmin):
    
    # 1. LIST DISPLAY: Salary table mein kya dikhega
    list_display = (
        'teacher',       # Teacher ka naam
        'salary_month',  # Kis mahine ki salary
        'amount',        # Kitni salary
        'status',        # Paid ya Pending
        'payment_date'   # Kis date ko pay ki gayi
    )
    
    # 2. LIST FILTER: Month aur Status se filter karna
    list_filter = (
        'status', 
        'salary_month'
    )
    
    # 3. SEARCH FIELDS: Teacher ke naam se salary record dhoondna
    search_fields = (
        'teacher__first_name', 
        'teacher__last_name'
    )
    
    # 4. ORDERING: Taaza payment dates upar show hon
    ordering = ('-payment_date', '-id')
    
    # 5. LIST EDITABLE: Bahir se hi salary ko Pending se Paid mark karne ke liye
    list_editable = ('status', 'payment_date')