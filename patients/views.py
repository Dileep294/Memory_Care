import json
from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import ensure_csrf_cookie
from accounts.decorators import role_required
from .forms import PatientEnrollmentForm, PatientEditForm
from .models import PatientProfile, CaregiverPatientRelationship


def get_caregiver_patient(user, patient_id):
    """
    Security gate: Fetches patient profile only if linked to this caregiver.
    Admins / superusers can access all patient profiles.
    Raises Http404 if patient doesn't exist or is not linked to the requesting caregiver.
    """
    if user.is_superuser or getattr(user, 'role', '') == 'ADMIN':
        return get_object_or_404(PatientProfile, id=patient_id)
    return get_object_or_404(PatientProfile, id=patient_id, caregivers=user)


@role_required(['CAREGIVER', 'ADMIN'])
def patient_list_view(request):
    """Lists all patients managed by the authenticated caregiver."""
    if request.user.is_superuser or request.user.role == 'ADMIN':
        patients = PatientProfile.objects.all().select_related('user')
    else:
        patients = request.user.managed_patients.all().select_related('user')

    return render(request, 'patients/patient_list.html', {
        'patients': patients,
        'title': 'My Loved Ones & Patients',
    })


@role_required(['CAREGIVER', 'ADMIN'])
def patient_detail_view(request, patient_id):
    """Displays detailed patient information, emergency contacts, and care actions."""
    from games.models import GameSession
    patient = get_caregiver_patient(request.user, patient_id)
    relationships = CaregiverPatientRelationship.objects.filter(patient=patient).select_related('caregiver')
    recent_sessions = GameSession.objects.filter(patient=patient).select_related('game').order_by('-session_date')[:6]

    return render(request, 'patients/patient_detail.html', {
        'patient': patient,
        'relationships': relationships,
        'recent_sessions': recent_sessions,
        'title': f"Patient Profile: {patient.full_name}",
    })


@role_required(['CAREGIVER', 'ADMIN'])
def patient_create_view(request):
    """Caregiver enrolls a new patient under their direct care."""
    if request.method == 'POST':
        form = PatientEnrollmentForm(request.POST, request.FILES)
        if form.is_valid():
            patient = form.save(caregiver_user=request.user)
            messages.success(request, f"Patient {patient.full_name} has been enrolled successfully!")
            return redirect('patients:detail', patient_id=patient.id)
        else:
            messages.error(request, "Please correct the errors in the form below.")
    else:
        form = PatientEnrollmentForm()

    return render(request, 'patients/patient_form.html', {
        'form': form,
        'is_edit': False,
        'title': 'Enroll New Patient',
    })


@role_required(['CAREGIVER', 'ADMIN'])
def patient_edit_view(request, patient_id):
    """Caregiver edits a linked patient's personal and clinical information."""
    patient = get_caregiver_patient(request.user, patient_id)

    if request.method == 'POST':
        form = PatientEditForm(request.POST, request.FILES, instance=patient)
        if form.is_valid():
            form.save()
            messages.success(request, f"Patient {patient.full_name}'s profile has been updated.")
            return redirect('patients:detail', patient_id=patient.id)
        else:
            messages.error(request, "Please check the errors below.")
    else:
        form = PatientEditForm(instance=patient)

    return render(request, 'patients/patient_form.html', {
        'form': form,
        'patient': patient,
        'is_edit': True,
        'title': f"Edit {patient.full_name}'s Profile",
    })


@role_required(['CAREGIVER', 'ADMIN'])
def patient_remove_relationship_view(request, patient_id):
    """
    Safely removes caregiver association with the patient.
    The patient record is preserved for safety and other caregivers.
    """
    patient = get_caregiver_patient(request.user, patient_id)

    if request.method == 'POST':
        # Remove relationship safely
        deleted_count, _ = CaregiverPatientRelationship.objects.filter(
            caregiver=request.user,
            patient=patient
        ).delete()

        if deleted_count > 0:
            messages.success(request, f"Successfully removed your caregiver connection to {patient.full_name}. Patient records remain safely preserved.")
        else:
            messages.info(request, "No active relationship found to remove.")

        return redirect('patients:list')

    return render(request, 'patients/patient_confirm_unlink.html', {
        'patient': patient,
        'title': f"Confirm Unlink: {patient.full_name}",
    })


@ensure_csrf_cookie
def voice_settings_api_view(request):
    """
    API endpoint for retrieving and updating patient voice assistance settings.
    Supports GET (fetch current preferences) and POST (save preferences).
    
    Payload / Parameters:
    - enabled: bool (default True)
    - speed: float (0.5 to 1.5, default 0.9)
    - language: str ('en', 'as', 'hi', default 'en')
    - patient_id: optional int (when caregiver updates on behalf of a patient)
    """
    patient_id = request.GET.get('patient_id')
    
    if request.method == 'POST':
        if request.content_type == 'application/json':
            try:
                data = json.loads(request.body.decode('utf-8'))
            except Exception:
                data = {}
        else:
            data = request.POST
        if not patient_id:
            patient_id = data.get('patient_id')
    else:
        data = {}

    target_profile = None
    if patient_id:
        try:
            pid = int(patient_id)
            if request.user.is_authenticated:
                if hasattr(request.user, 'patient_profile') and request.user.patient_profile.id == pid:
                    target_profile = request.user.patient_profile
                else:
                    target_profile = get_caregiver_patient(request.user, pid)
            else:
                return JsonResponse({'error': 'Authentication required to modify specific patient profile.'}, status=401)
        except (ValueError, Http404):
            return JsonResponse({'error': 'Patient profile not found or unauthorized.'}, status=404)
    elif request.user.is_authenticated and hasattr(request.user, 'patient_profile'):
        target_profile = request.user.patient_profile

    # 1. Handle POST update
    if request.method == 'POST':
        raw_enabled = data.get('enabled') if 'enabled' in data else data.get('voice_assistance_enabled')
        raw_speed = data.get('speed') if 'speed' in data else data.get('voice_speed')
        raw_lang = data.get('language') if 'language' in data else data.get('voice_language')

        enabled = None
        if raw_enabled is not None:
            if isinstance(raw_enabled, bool):
                enabled = raw_enabled
            elif isinstance(raw_enabled, str):
                enabled = raw_enabled.lower() in ('true', '1', 'yes', 'on')
            elif isinstance(raw_enabled, (int, float)):
                enabled = bool(raw_enabled)

        speed = None
        if raw_speed is not None:
            try:
                speed = float(raw_speed)
                if speed < 0.5 or speed > 1.5:
                    return JsonResponse({'error': 'Voice speed must be between 0.5 and 1.5.'}, status=400)
            except (ValueError, TypeError):
                return JsonResponse({'error': 'Invalid voice speed format.'}, status=400)

        lang = None
        if raw_lang is not None:
            raw_lang = str(raw_lang).strip().lower()
            allowed_langs = {'en', 'as', 'hi'}
            if raw_lang in allowed_langs:
                lang = raw_lang
            elif raw_lang.startswith('en'):
                lang = 'en'
            elif raw_lang.startswith('as'):
                lang = 'as'
            elif raw_lang.startswith('hi'):
                lang = 'hi'
            else:
                return JsonResponse({'error': f"Invalid language code '{raw_lang}'. Supported: en, as, hi."}, status=400)

        if target_profile:
            fields_to_update = ['updated_at']
            if enabled is not None:
                target_profile.voice_assistance_enabled = enabled
                fields_to_update.append('voice_assistance_enabled')
            if speed is not None:
                target_profile.voice_speed = speed
                fields_to_update.append('voice_speed')
            if lang is not None:
                target_profile.voice_language = lang
                fields_to_update.append('voice_language')

            target_profile.save(update_fields=fields_to_update)

            return JsonResponse({
                'success': True,
                'voice_assistance_enabled': target_profile.voice_assistance_enabled,
                'voice_speed': target_profile.voice_speed,
                'voice_language': target_profile.voice_language,
                'message': 'Voice settings successfully saved.'
            })
        else:
            # Store in session for guest or caregiver session
            current_settings = request.session.get('voice_settings', {
                'voice_assistance_enabled': True,
                'voice_speed': 0.9,
                'voice_language': 'en'
            })
            if enabled is not None:
                current_settings['voice_assistance_enabled'] = enabled
            if speed is not None:
                current_settings['voice_speed'] = speed
            if lang is not None:
                current_settings['voice_language'] = lang
            request.session['voice_settings'] = current_settings
            return JsonResponse({
                'success': True,
                'voice_assistance_enabled': current_settings['voice_assistance_enabled'],
                'voice_speed': current_settings['voice_speed'],
                'voice_language': current_settings['voice_language'],
                'message': 'Voice settings saved in session.'
            })

    # 2. Handle GET
    if target_profile:
        return JsonResponse({
            'success': True,
            'voice_assistance_enabled': target_profile.voice_assistance_enabled,
            'voice_speed': target_profile.voice_speed,
            'voice_language': target_profile.voice_language,
        })
    else:
        current_settings = request.session.get('voice_settings', {
            'voice_assistance_enabled': True,
            'voice_speed': 0.9,
            'voice_language': 'en'
        })
        return JsonResponse({
            'success': True,
            'voice_assistance_enabled': current_settings['voice_assistance_enabled'],
            'voice_speed': current_settings['voice_speed'],
            'voice_language': current_settings['voice_language'],
        })
