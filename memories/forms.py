from django import forms
from .models import FamiliarPerson, LifeMemory


class FamiliarPersonForm(forms.ModelForm):
    """Accessible form for caregivers to add/edit family members & familiar people."""

    class Meta:
        model = FamiliarPerson
        fields = [
            'name',
            'relationship',
            'photograph',
            'short_description',
            'voice_note',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g. Ananya (Bonty)'}),
            'relationship': forms.Select(attrs={'class': 'form-select form-select-lg accessible-input'}),
            'photograph': forms.ClearableFileInput(attrs={'class': 'form-control form-control-lg accessible-input'}),
            'short_description': forms.Textarea(attrs={
                'class': 'form-control accessible-input',
                'rows': 3,
                'placeholder': 'Familiar memories and memory cues (e.g. Loves making tea with you, calls you every evening...)'
            }),
            'voice_note': forms.ClearableFileInput(attrs={'class': 'form-control form-control-lg accessible-input'}),
        }


class LifeMemoryForm(forms.ModelForm):
    """Accessible form for caregivers to preserve life events, festivals & personal stories."""

    event_date = forms.DateField(
        label="Approximate Event Date (Optional)",
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-lg accessible-input'})
    )

    class Meta:
        model = LifeMemory
        fields = [
            'title',
            'category',
            'festival_name',
            'description',
            'photograph',
            'event_date',
            'voice_recording',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g. Dancing Rongali Bihu at the Village Courtyard'}),
            'category': forms.Select(attrs={'class': 'form-select form-select-lg accessible-input'}),
            'festival_name': forms.TextInput(attrs={'class': 'form-control form-control-lg accessible-input', 'placeholder': 'e.g. Rongali Bihu, Hornbill Festival, Losar, Durga Puja...'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control accessible-input',
                'rows': 4,
                'placeholder': 'Tell the story in simple, comforting, sensory words...'
            }),
            'photograph': forms.ClearableFileInput(attrs={'class': 'form-control form-control-lg accessible-input'}),
            'voice_recording': forms.ClearableFileInput(attrs={'class': 'form-control form-control-lg accessible-input'}),
        }
