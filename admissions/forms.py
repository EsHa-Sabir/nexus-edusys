from django import forms

from admissions.models import AdmissionRecord


# ==============================================================================
# 1. ADMISSION FORM CONFIGURATION
# ==============================================================================

class AdmissionForm(forms.ModelForm):
    """
    Form for creating and updating student admission records, 
    equipped with customized widgets and placeholder text for user interface styling.
    """
    
    class Meta:
        # Bind the form to the AdmissionRecord model
        model = AdmissionRecord
        
        # Specify the subset of model fields exposed in the form interface
        fields = ['class_level', 'admission_date', 'admission_fee', 'admission_type', 'remarks']
        
        # Define custom HTML/CSS attributes for form fields to support front-end frameworks like Bootstrap
        widgets = {
            'class_level': forms.Select(attrs={'class': 'form-select'}),
            'admission_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'admission_fee': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 5000'}),
            'admission_type': forms.Select(attrs={'class': 'form-select'}),
            'remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Optional remarks...'}),
        }

    def __init__(self, *args, **kwargs):
        """
        Initializes the form instance and customizes field options 
        such as placeholder prompts for select dropdowns.
        """
        super().__init__(*args, **kwargs)
        
        # Customize the default empty option label for the class level dropdown field
        if 'class_level' in self.fields:
            self.fields['class_level'].empty_label = "Choose Class Level"
            
        # Customize the default empty option label for the admission type dropdown field
        if 'admission_type' in self.fields:
            self.fields['admission_type'].empty_label = "Choose Admission Type"