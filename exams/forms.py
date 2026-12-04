from django import forms

from .models import ExamResult, ExamTerm


# ==============================================================================
# 1. EXAM TERM FORM CONFIGURATION
# ==============================================================================
class ExamTermForm(forms.ModelForm):
    """
    Form for creating and updating academic exam terms, 
    incorporating custom validation to ensure uniqueness of term and academic year combinations.
    """
    
    class Meta:
        model = ExamTerm
        fields = ['term_name', 'academic_year', 'is_locked']
        widgets = {
            'term_name': forms.Select(attrs={'class': 'form-select'}),
            'academic_year': forms.Select(attrs={'class': 'form-select'}),
            'is_locked': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['term_name'].choices = [('', 'Select Term')] + ExamTerm.TermType.choices
        self.fields['academic_year'].empty_label = "Select Academic Year"

    def clean(self):
        """
        Validates that a combination of the selected term name and academic year 
        does not already exist in the database during creation.
        """
        cleaned_data = super().clean()
        term_name = cleaned_data.get("term_name")
        academic_year = cleaned_data.get("academic_year")

        # Check for existing duplicate records matching the unique database constraint
        if term_name and academic_year:
            if ExamTerm.objects.filter(term_name=term_name, academic_year=academic_year).exists():
                # Restrict the uniqueness validation error strictly to new instance creation operations
                if not self.instance or not self.instance.pk:
                    raise forms.ValidationError(f"The term '{term_name}' already exists for the selected academic year.")
        
        return cleaned_data


# ==============================================================================
# 2. EXAM RESULT OVERRIDE FORM CONFIGURATION
# ==============================================================================

class ExamResultOverrideForm(forms.ModelForm):
    """
    Form allowing administrators or authorized personnel to override 
    student exam marks, styled with Bootstrap classes and decimal step configurations.
    """
    
    class Meta:
        # Bind the form to the ExamResult model
        model = ExamResult
        
        # Specify the target fields available for mark overrides
        fields = ['obtained_marks', 'total_marks']
        
        # Apply Bootstrap form control classes and step attributes for fractional marks support
        widgets = {
            'obtained_marks': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'total_marks': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }