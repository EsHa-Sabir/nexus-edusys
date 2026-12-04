from django import forms

from accounts.models import Admin, Student, Teacher, User


# ==============================================================================
# SECTION 1: AUTHENTICATION FORMS
# Handles user login credentials, validation inputs, and UI attributes.
# ==============================================================================

class LoginForm(forms.Form):
    """
    Form for handling user login credentials.
    Provides email and password input fields with HTML5 attributes and styling.
    """
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Email',
                'autofocus': True,
            }
        )
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Password',
            }
        )
    )


# ==============================================================================
# SECTION 2: USER PROFILE & MEDIA FORMS
# Manages profile image uploads and updates for user accounts.
# ==============================================================================

class UserImageForm(forms.ModelForm):
    """
    Form for uploading or updating a user's profile image.
    Explicitly marks the image field as optional to allow profile updates 
    without forcing re-upload of media files.
    """
    class Meta:
        model = User
        fields = ['profile_image']
        widgets = {
            'profile_image': forms.FileInput(
                attrs={
                    'class': 'form-control',
                    'accept': 'image/*',
                }
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ensure image upload is optional so text updates proceed without validation errors
        self.fields['profile_image'].required = False


# ==============================================================================
# SECTION 3: ADMINISTRATIVE FORMS
# Manages admin profile details and superadmin management controls.
# ==============================================================================

class AdminProfileForm(forms.ModelForm):
    """
    Form for school administrators to update their basic contact and identity details.
    """
    class Meta:
        model = Admin
        fields = ['full_name', 'phone', 'cnic', 'address']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'cnic': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class AdminManagementForm(forms.ModelForm):
    """
    Superadmin form for managing administrative accounts, including operational status.
    """
    class Meta:
        model = Admin
        fields = ['full_name', 'phone', 'cnic', 'address', 'employment_status']
        widgets = {
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Full Name'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Phone Number'}),
            'cnic': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'CNIC'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Address'}),
            'employment_status': forms.Select(attrs={'class': 'form-select'}),
        }


# ==============================================================================
# SECTION 4: ACADEMIC STAFF (TEACHER) FORMS
# Handles teacher profile management, employment records, and profile updates.
# ==============================================================================

class TeacherForm(forms.ModelForm):
    """
    Form for managing teacher profile records and employment status.
    Configures standard form controls and placeholder labels for selection dropdowns.
    """
    class Meta:
        model = Teacher
        fields = [
            'first_name', 'last_name', 'qualification', 'designation',
            'phone', 'address', 'cnic', 'gender', 'employment_status'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'qualification': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. M.Sc Mathematics'}),
            'designation': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Senior Teacher'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '03001234567'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Residential Address'}),
            'cnic': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '35202-1234567-1'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'employment_status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Configure user-friendly default choices for select fields
        if 'gender' in self.fields:
            self.fields['gender'].empty_label = "Select Gender"
        if 'employment_status' in self.fields:
            self.fields['employment_status'].empty_label = "Select Employment Status"


class TeacherProfileForm(forms.ModelForm):
    """
    Form for teachers to update their own personal and contact details.
    """
    class Meta:
        model = Teacher
        fields = ['first_name', 'last_name', 'qualification', 'designation', 'phone', 'cnic', 'address', 'gender']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'qualification': forms.TextInput(attrs={'class': 'form-control'}),
            'designation': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'cnic': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
        }


# ==============================================================================
# SECTION 5: STUDENT FORMS
# Handles student registration, profile management, and demographic records.
# ==============================================================================

class StudentProfileForm(forms.ModelForm):
    """
    Form for creating and managing student demographic and registration records.
    """
    class Meta:
        model = Student
        fields = [
            'first_name', 'last_name', 'father_name', 'date_of_birth',
            'emergency_phone', 'home_phone', 'address', 'b_form_no',
            'gender', 'registration_status'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last Name'}),
            'father_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Father Name'}),
            'date_of_birth': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'emergency_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '03001234567'}),
            'home_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '03001234567'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Residential Address'}),
            'b_form_no': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '35202-1234567-1'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'registration_status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set placeholder labels for empty option choices
        if 'gender' in self.fields:
            self.fields['gender'].empty_label = "Select Gender"
        if 'registration_status' in self.fields:
            self.fields['registration_status'].empty_label = "Select Registration Status"
            
            
            
            
            
            
class StudentSelfProfileForm(forms.ModelForm):
    """
    Form allowing students to update their own contact details and residential address,
    while keeping core official identity records restricted to administrators.
    """
    class Meta:
        model = Student
        fields = ['emergency_phone', 'home_phone', 'address']
        widgets = {
            'emergency_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '03001234567'}),
            'home_phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '03001234567'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Residential Address'}),
        }