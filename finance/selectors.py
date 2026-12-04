from django.db.models import Q
from .models import StudentFee, TeacherSalary


# ==============================================================================
# 1. STUDENT FEE SELECTORS & QUERY OPTIMIZATIONS
# ==============================================================================

def get_fees_list(search_query=None, status_filter=None):
    """
    Retrieves and filters a queryset of student fee records based on search keywords 
    (student name or fee month) and payment status, optimized with select_related.
    """
    # Fetch base fee queryset ordered by due date in descending order, optimizing student relations
    queryset = StudentFee.objects.select_related('enrollment__student').all().order_by('-due_date')
    
    # Apply keyword filtering across student names and fee month if search parameter is provided
    if search_query:
        queryset = queryset.filter(
            Q(enrollment__student__first_name__icontains=search_query) |
            Q(enrollment__student__last_name__icontains=search_query) |
            Q(fee_month__icontains=search_query)
        )
        
    # Apply payment status filter if parameter is provided
    if status_filter:
        queryset = queryset.filter(status=status_filter)
        
    return queryset


def get_fee_by_id(fee_id: int):
    """
    Retrieves a single student fee record matching the given primary key identifier.
    """
    return StudentFee.objects.get(id=fee_id)


# ==============================================================================
# 2. TEACHER SALARY SELECTORS & QUERY OPTIMIZATIONS
# ==============================================================================

def get_salaries_list(search_query=None, status_filter=None):
    """
    Retrieves and filters a queryset of teacher salary payroll records based on search keywords 
    (teacher name or salary month) and disbursement status, optimized with select_related.
    """
    # Fetch base salary queryset ordered by salary month, optimizing teacher relations
    queryset = TeacherSalary.objects.select_related('teacher').all().order_by('-salary_month')
    
    # Apply keyword filtering across teacher names and salary month if search parameter is provided
    if search_query:
        queryset = queryset.filter(
            Q(teacher__first_name__icontains=search_query) |
            Q(teacher__last_name__icontains=search_query) |
            Q(salary_month__icontains=search_query)
        )
        
    # Apply disbursement status filter if parameter is provided
    if status_filter:
        queryset = queryset.filter(status=status_filter)
        
    return queryset


def get_salary_by_id(salary_id: int):
    """
    Retrieves a single teacher salary record matching the given primary key identifier.
    """
    return TeacherSalary.objects.get(id=salary_id)