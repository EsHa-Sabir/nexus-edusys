from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.paginator import Paginator

from accounts.decorators import role_required
from accounts.models import Role
from . import selectors, services
from .forms import StudentFeeForm, TeacherSalaryForm


# ==============================================================================
# 1. STUDENT FEE VIEWS & MANAGEMENT ACTIONS
# ==============================================================================

@role_required(allowed_roles=[Role.ADMIN])
def fee_list_view(request):
    """
    Renders the student fee management list with support for keyword search, 
    payment status filtering, pagination, and bulk deletion actions.
    """
    # Handle bulk deletion of selected fee records from POST request
    if request.method == "POST" and request.POST.get("bulk_delete"):
        selected_ids = request.POST.getlist("selected_items")
        if selected_ids:
            services.bulk_delete_fees(selected_ids)
            messages.success(request, "Selected fee records have been successfully deleted.")
        return redirect('finance:fee_list')

    # Extract search query and status filter parameters from GET request
    search_query = request.GET.get('search', '').strip()
    status_filter = request.GET.get('status', '')

    # Retrieve filtered queryset via the selector layer
    queryset = selectors.get_fees_list(search_query, status_filter)
    
    # Paginate fee records, displaying 10 items per page
    paginator = Paginator(queryset, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    
    # Render the fee list template with pagination and filter context
    return render(request, 'finance/fee_list.html', {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
    })


@role_required(allowed_roles=[Role.ADMIN])
def create_update_fee_view(request, fee_id=None):
    """
    Handles both the creation of a new student fee entry and the updating 
    of an existing fee record using a shared form template.
    """
    fee_instance = selectors.get_fee_by_id(fee_id) if fee_id else None
    action = "Update" if fee_id else "Generate"

    if request.method == "POST":
        form = StudentFeeForm(request.POST, instance=fee_instance)
        if form.is_valid():
            form.save()
            messages.success(request, f"Fee {action.lower()}d successfully.")
            return redirect('finance:fee_list')
    else:
        form = StudentFeeForm(instance=fee_instance)

    return render(request, 'finance/create_update_form.html', {
        'form': form, 
        'action': action, 
        'module': 'Student Fee', 
        'cancel_url': 'finance:fee_list'
    })


@role_required(allowed_roles=[Role.ADMIN])
def delete_fee_action(request, fee_id):
    """
    Deletes a single specific student fee record and redirects back to the fee list.
    """
    services.delete_fee(fee_id)
    messages.success(request, "Fee record deleted successfully.")
    return redirect('finance:fee_list')


@role_required(allowed_roles=[Role.ADMIN])
def pay_fee_action(request, fee_id):
    """
    Marks a specific student fee record as paid, recording the payment date,
    and handles any validation errors gracefully via messages.
    """
    try:
        services.mark_fee_as_paid(fee_id)
        messages.success(request, "Cash collected and fee marked as Paid!")
    except Exception as e:
        messages.error(request, str(e))
    return redirect('finance:fee_list')


# ==============================================================================
# 2. TEACHER SALARY VIEWS & MANAGEMENT ACTIONS
# ==============================================================================

@role_required(allowed_roles=[Role.ADMIN])
def salary_list_view(request):
    """
    Renders the teacher salary payroll list with support for keyword search, 
    disbursement status filtering, pagination, and bulk deletion actions.
    """
    # Handle bulk deletion of selected salary records from POST request
    if request.method == "POST" and request.POST.get("bulk_delete"):
        selected_ids = request.POST.getlist("selected_items")
        if selected_ids:
            services.bulk_delete_salaries(selected_ids)
            messages.success(request, "Selected salary records have been successfully deleted.")
        return redirect('finance:salary_list')

    # Extract search query and status filter parameters from GET request
    search_query = request.GET.get('search', '').strip()
    status_filter = request.GET.get('status', '')

    # Retrieve filtered salary queryset via the selector layer
    queryset = selectors.get_salaries_list(search_query, status_filter)
    
    # Paginate salary records, displaying 10 items per page
    paginator = Paginator(queryset, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    
    # Render the salary list template with pagination and filter context
    return render(request, 'finance/salary_list.html', {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
    })


@role_required(allowed_roles=[Role.ADMIN])
def create_update_salary_view(request, salary_id=None):
    """
    Handles both the creation of a new teacher salary entry and the updating 
    of an existing payroll record using a shared form template.
    """
    salary_instance = selectors.get_salary_by_id(salary_id) if salary_id else None
    action = "Update" if salary_id else "Generate"

    if request.method == "POST":
        form = TeacherSalaryForm(request.POST, instance=salary_instance)
        if form.is_valid():
            form.save()
            messages.success(request, f"Salary {action.lower()}d successfully.")
            return redirect('finance:salary_list')
    else:
        form = TeacherSalaryForm(instance=salary_instance)

    return render(request, 'finance/create_update_form.html', {
        'form': form, 
        'action': action, 
        'module': 'Teacher Salary', 
        'cancel_url': 'finance:salary_list'
    })


@role_required(allowed_roles=[Role.ADMIN])
def delete_salary_action(request, salary_id):
    """
    Deletes a single specific teacher salary record and redirects back to the salary list.
    """
    services.delete_salary(salary_id)
    messages.success(request, "Salary record deleted successfully.")
    return redirect('finance:salary_list')


@role_required(allowed_roles=[Role.ADMIN])
def pay_salary_action(request, salary_id):
    """
    Marks a specific teacher salary record as paid, recording the payment date,
    and handles any validation errors gracefully via messages.
    """
    try:
        services.mark_salary_as_paid(salary_id)
        messages.success(request, "Salary marked as Paid!")
    except Exception as e:
        messages.error(request, str(e)) 
    return redirect('finance:salary_list')