from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import User


class AccessibleLoginForm(AuthenticationForm):
    """Accessible login form with large text inputs and clear labeling for elderly and caregivers."""

    username = forms.CharField(
        label="Username or ID",
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg accessible-input',
            'placeholder': 'Enter your username',
            'autocomplete': 'username',
            'aria-label': 'Username or ID',
            'required': True,
        })
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg accessible-input',
            'placeholder': 'Enter your password',
            'autocomplete': 'current-password',
            'aria-label': 'Password',
            'required': True,
        })
    )


class PatientRegistrationForm(forms.ModelForm):
    """Registration form tailored for patients or caregivers enrolling a patient."""

    password = forms.CharField(
        label="Create Password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg accessible-input',
            'placeholder': 'At least 8 characters',
            'autocomplete': 'new-password'
        }),
        help_text="Choose a secure, easy-to-remember password."
    )
    confirm_password = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg accessible-input',
            'placeholder': 'Re-enter your password',
            'autocomplete': 'new-password'
        }),
        help_text="Re-type your chosen password to confirm."
    )

    LANGUAGE_CHOICES = [
        ('English', 'English'),
        ('Assamese', 'Assamese (অসমীয়া)'),
        ('Bengali', 'Bengali (বাংলা)'),
        ('Manipuri', 'Manipuri (মৈতৈলোন্)'),
        ('Hindi', 'Hindi (हिन्दी)'),
    ]

    preferred_language = forms.ChoiceField(
        choices=LANGUAGE_CHOICES,
        label="Preferred Language",
        widget=forms.Select(attrs={'class': 'form-select form-select-lg accessible-input'})
    )

    class Meta:
        model = User
        fields = [
            'username',
            'first_name',
            'last_name',
            'emergency_contact_name',
            'emergency_contact_phone',
            'preferred_language',
        ]
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g. grandpa_borah'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'Last Name'}),
            'emergency_contact_name': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'Primary contact person name'}),
            'emergency_contact_phone': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g. +91 9876543210'}),
        }
        labels = {
            'username': 'Choose a Username',
            'first_name': 'Patient First Name',
            'last_name': 'Patient Last Name',
            'emergency_contact_name': 'Emergency Contact Person',
            'emergency_contact_phone': 'Emergency Contact Phone Number',
        }

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', 'Passwords do not match. Please re-enter carefully.')

        if password:
            validate_password(password)

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.PATIENT
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


class CaregiverRegistrationForm(forms.ModelForm):
    """Registration form tailored for caregivers."""

    password = forms.CharField(
        label="Create Password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg accessible-input',
            'placeholder': 'At least 8 characters',
            'autocomplete': 'new-password'
        })
    )
    confirm_password = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control form-control-lg accessible-input',
            'placeholder': 'Re-enter your password',
            'autocomplete': 'new-password'
        })
    )

    class Meta:
        model = User
        fields = [
            'username',
            'first_name',
            'last_name',
            'email',
            'phone_number',
            'relationship_to_patient',
        ]
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'Caregiver username'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'First Name'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'Last Name'}),
            'email': forms.EmailInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'name@example.com'}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': '+91 9876543210'}),
            'relationship_to_patient': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g. Daughter, Son, Spouse, Nurse'}),
        }
        labels = {
            'username': 'Caregiver Username',
            'email': 'Email Address',
            'phone_number': 'Phone Number',
            'relationship_to_patient': 'Relationship to Patient',
        }

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', 'Passwords do not match. Please re-enter carefully.')

        if password:
            validate_password(password)

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.CAREGIVER
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user
