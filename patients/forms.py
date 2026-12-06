from django import forms
from django.contrib.auth import get_user_model
from django.db import transaction
from .models import PatientProfile, CaregiverPatientRelationship

User = get_user_model()


class PatientEnrollmentForm(forms.ModelForm):
    """Accessible form for caregivers to register and enroll a patient."""

    first_name = forms.CharField(
        label="Patient First Name",
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g. Hemanta'})
    )
    last_name = forms.CharField(
        label="Patient Last Name",
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g. Borah'})
    )
    username = forms.CharField(
        label="Choose Patient Username / ID",
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g. borah_dadu'})
    )
    password = forms.CharField(
        label="Account Password",
        widget=forms.PasswordInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'Safe password for patient login'}),
        help_text="Choose a password that you or your loved one can remember."
    )
    relationship_type = forms.CharField(
        label="Your Relationship to Patient",
        max_length=50,
        initial='Family Caregiver',
        widget=forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g. Daughter, Son, Spouse, Nurse'})
    )

    class Meta:
        model = PatientProfile
        fields = [
            'age',
            'dementia_stage',
            'preferred_language',
            'voice_assistance_enabled',
            'voice_language',
            'voice_speed',
            'emergency_contact_name',
            'emergency_contact_number',
            'address',
            'interests_and_hobbies',
            'profile_photo',
        ]
        widgets = {
            'age': forms.NumberInput(attrs={'class': 'form-control form-control-lg accessible-input', 'min': 30, 'max': 125}),
            'dementia_stage': forms.Select(attrs={'class': 'form-select form-select-lg accessible-input'}),
            'preferred_language': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g. Assamese, Bengali, Manipuri, Hindi, English'}),
            'voice_assistance_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input ms-0 me-2', 'style': 'width: 1.8rem; height: 1.8rem;'}),
            'voice_language': forms.Select(attrs={'class': 'form-select form-select-lg accessible-input'}),
            'voice_speed': forms.NumberInput(attrs={'class': 'form-control form-control-lg accessible-input', 'step': '0.05', 'min': '0.5', 'max': '1.5'}),
            'emergency_contact_name': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'Emergency contact person'}),
            'emergency_contact_number': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': '+91 9876543210'}),
            'address': forms.Textarea(attrs={'class': 'form-control accessible-input', 'rows': 2, 'placeholder': 'Home or facility address'}),
            'interests_and_hobbies': forms.Textarea(attrs={'class': 'form-control accessible-input', 'rows': 3, 'placeholder': 'Favorite songs, tea gardens, Bihu memories, folklore, crafts...'}),
            'profile_photo': forms.ClearableFileInput(attrs={'class': 'form-control form-control-lg accessible-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'voice_assistance_enabled' in self.fields:
            self.fields['voice_assistance_enabled'].required = False
            self.fields['voice_assistance_enabled'].initial = True
        if 'voice_language' in self.fields:
            self.fields['voice_language'].required = False
            self.fields['voice_language'].initial = 'en'
        if 'voice_speed' in self.fields:
            self.fields['voice_speed'].required = False
            self.fields['voice_speed'].initial = 0.9

    def clean_voice_language(self):
        return self.cleaned_data.get('voice_language') or 'en'

    def clean_voice_speed(self):
        return self.cleaned_data.get('voice_speed') or 0.9

    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("This username is already taken. Please choose another username.")
        return username

    @transaction.atomic
    def save(self, caregiver_user):
        # 1. Create underlying patient User
        patient_user = User.objects.create_user(
            username=self.cleaned_data['username'],
            password=self.cleaned_data['password'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
            role=User.Role.PATIENT,
            emergency_contact_name=self.cleaned_data['emergency_contact_name'],
            emergency_contact_phone=self.cleaned_data['emergency_contact_number'],
            preferred_language=self.cleaned_data['preferred_language']
        )

        # 2. Create PatientProfile
        profile = super().save(commit=False)
        profile.user = patient_user
        profile.save()

        # 3. Establish Caregiver Relationship
        CaregiverPatientRelationship.objects.create(
            caregiver=caregiver_user,
            patient=profile,
            relationship_type=self.cleaned_data.get('relationship_type', 'Family Caregiver'),
            is_primary=True
        )
        return profile


class PatientEditForm(forms.ModelForm):
    """Form for editing an existing patient's profile and basic info."""

    first_name = forms.CharField(
        label="First Name",
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input'})
    )
    last_name = forms.CharField(
        label="Last Name",
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input'})
    )

    class Meta:
        model = PatientProfile
        fields = [
            'age',
            'dementia_stage',
            'preferred_language',
            'voice_assistance_enabled',
            'voice_language',
            'voice_speed',
            'emergency_contact_name',
            'emergency_contact_number',
            'address',
            'interests_and_hobbies',
            'profile_photo',
        ]
        widgets = {
            'age': forms.NumberInput(attrs={'class': 'form-control form-control-lg accessible-input', 'min': 30, 'max': 125}),
            'dementia_stage': forms.Select(attrs={'class': 'form-select form-select-lg accessible-input'}),
            'preferred_language': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input'}),
            'voice_assistance_enabled': forms.CheckboxInput(attrs={'class': 'form-check-input ms-0 me-2', 'style': 'width: 1.8rem; height: 1.8rem;'}),
            'voice_language': forms.Select(attrs={'class': 'form-select form-select-lg accessible-input'}),
            'voice_speed': forms.NumberInput(attrs={'class': 'form-control form-control-lg accessible-input', 'step': '0.05', 'min': '0.5', 'max': '1.5'}),
            'emergency_contact_name': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input'}),
            'emergency_contact_number': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input'}),
            'address': forms.Textarea(attrs={'class': 'form-control accessible-input', 'rows': 2}),
            'interests_and_hobbies': forms.Textarea(attrs={'class': 'form-control accessible-input', 'rows': 3}),
            'profile_photo': forms.ClearableFileInput(attrs={'class': 'form-control form-control-lg accessible-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user:
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
        if 'voice_assistance_enabled' in self.fields:
            self.fields['voice_assistance_enabled'].required = False
        if 'voice_language' in self.fields:
            self.fields['voice_language'].required = False
        if 'voice_speed' in self.fields:
            self.fields['voice_speed'].required = False

    def clean_voice_language(self):
        val = self.cleaned_data.get('voice_language')
        if not val and self.instance:
            return self.instance.voice_language
        return val or 'en'

    def clean_voice_speed(self):
        val = self.cleaned_data.get('voice_speed')
        if val is None and self.instance:
            return self.instance.voice_speed
        return val if val is not None else 0.9

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.user.first_name = self.cleaned_data['first_name']
        profile.user.last_name = self.cleaned_data['last_name']
        profile.user.save()
        if commit:
            profile.save()
        return profile
