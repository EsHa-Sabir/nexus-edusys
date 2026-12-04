from django import forms
from .models import StudentFee, TeacherSalary


# ==============================================================================
# 1. BASE FORM SETUP & AUTOMATED BOOTSTRAP STYLING
# ==============================================================================

class BaseFormSetup(forms.ModelForm):
    """
    A base ModelForm class that automatically injects Bootstrap form classes 
    and customizes dropdown empty labels for consistent UI rendering across forms.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Iterate through all form fields to dynamically assign appropriate widget attributes
        for field_name, field in self.fields.items():
            
            # Style checkbox inputs with Bootstrap check-input class
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({'class': 'form-check-input'})
            
            # Style select dropdowns and customize empty choice labels dynamically
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs.update({'class': 'form-select'})
                
                # Generate a user-friendly custom empty label based on field name or label
                label_title = field.label or field_name.replace('_', ' ').title()
                custom_empty_text = f"Choose {label_title}"

                # Handle normal ChoiceFields (e.g., fee_month, salary_month, status)
                if hasattr(field, 'choices'):
                    choices = list(field.choices)
                    # If the first choice is an empty string/default placeholder (---------), replace it
                    if choices and choices[0][0] in ('', None):
                        choices[0] = ('', custom_empty_text)
                        field.choices = choices
                
                # Handle ModelChoiceFields for Foreign Keys (e.g., enrollment, teacher)
                if hasattr(field, 'empty_label'):
                    field.empty_label = custom_empty_text

            # Style date and datetime inputs with standard form control and date picker type
            elif isinstance(field.widget, (forms.DateInput, forms.DateTimeInput)):
                field.widget.attrs.update({'class': 'form-control', 'type': 'date'})
            
            # Fallback for all other regular text or number inputs
            else:
                field.widget.attrs.update({'class': 'form-control'})


# ==============================================================================
# 2. STUDENT FEE MANAGEMENT FORM
# ==============================================================================

class StudentFeeForm(BaseFormSetup):
    """
    Form for creating and updating student fee payment records.
    """
    class Meta:
        model = StudentFee
        fields = ['enrollment', 'fee_month', 'amount', 'due_date', 'status']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add a custom input placeholder for the fee amount field
        self.fields['amount'].widget.attrs.update({'placeholder': 'Enter Fee Amount'})


# ==============================================================================
# 3. TEACHER SALARY MANAGEMENT FORM
# ==============================================================================

class TeacherSalaryForm(BaseFormSetup):
    """
    Form for creating and updating teacher salary disbursement records.
    """
    class Meta:
        model = TeacherSalary
        fields = ['teacher', 'salary_month', 'amount', 'status']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add a custom input placeholder for the salary amount field
        self.fields['amount'].widget.attrs.update({'placeholder': 'Enter Salary Amount'})