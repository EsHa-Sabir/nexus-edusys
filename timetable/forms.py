from django import forms
from .models import Timetable
from academics.models import SubjectAllocation, StudyGroup


# ==============================================================================
# 1. TIMETABLE FORM & FIELD CUSTOMIZATION
# ==============================================================================

class TimetableForm(forms.ModelForm):
    """
    Form for scheduling timetable periods, allocating subjects, study groups, 
    time slots, and operational days for a given class section.
    """
    
    class Meta:
        model = Timetable
        fields = ['subject_allocation', 'study_group', 'day', 'period_number', 'start_time', 'end_time']
        widgets = {
            # Select dropdown widget for selecting the day of the week
            'day': forms.Select(attrs={'class': 'form-select'}),
            
            # Number input widget for specifying the sequence period number (minimum value set to 1)
            'period_number': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            
            # Time input widget for specifying the period starting time
            'start_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            
            # Time input widget for specifying the period ending time
            'end_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            
            # Select dropdown widget for assigning a subject allocation
            'subject_allocation': forms.Select(attrs={'class': 'form-select'}),
            
            # Select dropdown widget for assigning an optional study group
            'study_group': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        """
        Initializes the form instance, extracts optional class section context, 
        customizes empty choice labels, and dynamically filters querysets.
        """
        class_section = kwargs.pop('class_section', None)
        super().__init__(*args, **kwargs)
        
        # Define custom empty placeholder labels for foreign key fields (Subject & Study Group)
        self.fields['subject_allocation'].empty_label = "Select Subject (Compulsory)"
        self.fields['study_group'].empty_label = "Select Study Group (Elective)"
        
        # Customize the choice list options for the day field to update the default blank entry
        day_choices = list(self.fields['day'].choices)
        if day_choices and day_choices[0][0] == '':
            day_choices[0] = ('', 'Select Day') # Replace the default Django blank option '---------' with a user-friendly label
            self.fields['day'].choices = day_choices

        # Filter querysets if a specific class section context is provided during initialization
        if class_section:
            # Restrict querysets to only show subjects and study groups associated with the specified class section and level
            self.fields['subject_allocation'].queryset = SubjectAllocation.objects.filter(class_section=class_section)
            self.fields['study_group'].queryset = StudyGroup.objects.filter(class_level=class_section.class_level)