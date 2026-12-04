from django import forms
from .models import Notice, NoticeDistribution


# ==============================================================================
# SECTION 1: NOTICE FORM & TARGET CONFIGURATION
# ==============================================================================

class NoticeForm(forms.ModelForm):
    """
    Form for creating and broadcasting notices across various organizational targets
    (e.g., specific classes, sections, students, or teachers).
    """

    target_type = forms.ChoiceField(
        choices=NoticeDistribution.TargetType.choices,
        widget=forms.Select(attrs={'class': 'form-select', 'id': 'target_type_select'})
    )
    target_id = forms.IntegerField(
        required=False,
        widget=forms.HiddenInput(attrs={'id': 'target_id_input'})
    )

    class Meta:
        model = Notice
        fields = ['title', 'priority', 'message']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Notice Title'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'message': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Write notice description here...'}
            ),
        }