from django.contrib import messages
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from accounts.decorators import role_required
from patients.models import PatientProfile
from .forms import FamiliarPersonForm, LifeMemoryForm
from .models import FamiliarPerson, LifeMemory


def get_caregiver_patient(user, patient_id):
    """Security check ensuring caregiver is authorized for this patient."""
    if user.is_superuser or getattr(user, 'role', '') == 'ADMIN':
        return get_object_or_404(PatientProfile, id=patient_id)
    return get_object_or_404(PatientProfile, id=patient_id, caregivers=user)


# ==========================================
# PATIENT VIEWS ("PEOPLE I KNOW" & "STORIES")
# ==========================================

@role_required(['PATIENT', 'ADMIN'])
def patient_people_view(request):
    """
    "People I Know" Album: High visibility, tactile gallery of familiar family and friends.
    Displays clear portrait photos, relationship badges, and interactive audio voice notes.
    """
    if hasattr(request.user, 'patient_profile'):
        patient = request.user.patient_profile
    elif request.user.is_superuser:
        patient = PatientProfile.objects.first()
        if not patient:
            messages.info(request, "Please enroll a patient first.")
            return redirect('patients:create')
    else:
        messages.error(request, "No patient profile associated with this account.")
        return redirect('core:home')

    people = FamiliarPerson.objects.filter(patient=patient)

    return render(request, 'memories/patient_people.html', {
        'patient': patient,
        'people': people,
        'title': "People I Know & Love",
    })


@role_required(['PATIENT', 'ADMIN'])
def patient_stories_view(request):
    """
    "Life Story & Memories" Album: Gentle chronological and cultural story cards.
    Displays festivals (Bihu, Hornbill, Losar), photographs, and voice narration.
    """
    if hasattr(request.user, 'patient_profile'):
        patient = request.user.patient_profile
    elif request.user.is_superuser:
        patient = PatientProfile.objects.first()
        if not patient:
            messages.info(request, "Please enroll a patient first.")
            return redirect('patients:create')
    else:
        messages.error(request, "No patient profile associated with this account.")
        return redirect('core:home')

    memories = LifeMemory.objects.filter(patient=patient)

    return render(request, 'memories/patient_stories.html', {
        'patient': patient,
        'memories': memories,
        'title': "My Life Stories & Memories",
    })


# ==========================================
# CAREGIVER VIEWS (UPLOAD & MANAGE)
# ==========================================

@role_required(['CAREGIVER', 'ADMIN'])
def caregiver_overview_view(request, patient_id=None):
    """Caregiver memory manager for adding and editing people and stories."""
    if request.user.is_superuser or request.user.role == 'ADMIN':
        patients = PatientProfile.objects.all()
    else:
        patients = request.user.managed_patients.all()

    if not patient_id and patients.exists():
        patient = patients.first()
    elif patient_id:
        patient = get_caregiver_patient(request.user, patient_id)
    else:
        messages.info(request, "Please enroll a patient first.")
        return redirect('patients:create')

    people = FamiliarPerson.objects.filter(patient=patient)
    memories = LifeMemory.objects.filter(patient=patient)

    return render(request, 'memories/caregiver_overview.html', {
        'current_patient': patient,
        'patients': patients,
        'people': people,
        'memories': memories,
        'title': f"Memory Albums for {patient.full_name}",
    })


@role_required(['CAREGIVER', 'ADMIN'])
def person_create_view(request, patient_id):
    """Caregiver adds a familiar person to the patient's album."""
    patient = get_caregiver_patient(request.user, patient_id)

    if request.method == 'POST':
        form = FamiliarPersonForm(request.POST, request.FILES)
        if form.is_valid():
            person = form.save(commit=False)
            person.patient = patient
            person.created_by = request.user
            person.save()
            messages.success(request, f"Added '{person.name}' to {patient.full_name}'s People Album!")
            return redirect('memories:caregiver_overview_patient', patient_id=patient.id)
        else:
            messages.error(request, "Please check the errors below.")
    else:
        form = FamiliarPersonForm()

    return render(request, 'memories/person_form.html', {
        'form': form,
        'patient': patient,
        'is_edit': False,
        'title': f"Add Familiar Person for {patient.full_name}",
    })


@role_required(['CAREGIVER', 'ADMIN'])
def person_edit_view(request, person_id):
    """Caregiver edits a familiar person's details, photo, or audio."""
    if request.user.is_superuser or request.user.role == 'ADMIN':
        person = get_object_or_404(FamiliarPerson, id=person_id)
    else:
        person = get_object_or_404(FamiliarPerson, id=person_id, patient__caregivers=request.user)

    if request.method == 'POST':
        form = FamiliarPersonForm(request.POST, request.FILES, instance=person)
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated details for '{person.name}'.")
            return redirect('memories:caregiver_overview_patient', patient_id=person.patient.id)
        else:
            messages.error(request, "Please fix the highlighted errors.")
    else:
        form = FamiliarPersonForm(instance=person)

    return render(request, 'memories/person_form.html', {
        'form': form,
        'person': person,
        'patient': person.patient,
        'is_edit': True,
        'title': f"Edit Person: {person.name}",
    })


@role_required(['CAREGIVER', 'ADMIN'])
def person_delete_view(request, person_id):
    """Caregiver deletes a familiar person entry."""
    if request.user.is_superuser or request.user.role == 'ADMIN':
        person = get_object_or_404(FamiliarPerson, id=person_id)
    else:
        person = get_object_or_404(FamiliarPerson, id=person_id, patient__caregivers=request.user)

    patient_id = person.patient.id
    if request.method == 'POST':
        name = person.name
        person.delete()
        messages.success(request, f"Removed '{name}' from the People Album.")
        return redirect('memories:caregiver_overview_patient', patient_id=patient_id)

    return render(request, 'memories/person_confirm_delete.html', {
        'person': person,
        'title': f"Confirm Delete: {person.name}",
    })


@role_required(['CAREGIVER', 'ADMIN'])
def memory_create_view(request, patient_id):
    """Caregiver records a life story, cultural festival, or family memory."""
    patient = get_caregiver_patient(request.user, patient_id)

    if request.method == 'POST':
        form = LifeMemoryForm(request.POST, request.FILES)
        if form.is_valid():
            memory = form.save(commit=False)
            memory.patient = patient
            memory.created_by = request.user
            memory.save()
            messages.success(request, f"Saved memory '{memory.title}' for {patient.full_name}!")
            return redirect('memories:caregiver_overview_patient', patient_id=patient.id)
        else:
            messages.error(request, "Please check the errors below.")
    else:
        form = LifeMemoryForm()

    return render(request, 'memories/memory_form.html', {
        'form': form,
        'patient': patient,
        'is_edit': False,
        'title': f"Add Life Story & Memory for {patient.full_name}",
    })


@role_required(['CAREGIVER', 'ADMIN'])
def memory_edit_view(request, memory_id):
    """Caregiver edits a life story or memory."""
    if request.user.is_superuser or request.user.role == 'ADMIN':
        memory = get_object_or_404(LifeMemory, id=memory_id)
    else:
        memory = get_object_or_404(LifeMemory, id=memory_id, patient__caregivers=request.user)

    if request.method == 'POST':
        form = LifeMemoryForm(request.POST, request.FILES, instance=memory)
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated memory '{memory.title}'.")
            return redirect('memories:caregiver_overview_patient', patient_id=memory.patient.id)
        else:
            messages.error(request, "Please check the highlighted errors.")
    else:
        form = LifeMemoryForm(instance=memory)

    return render(request, 'memories/memory_form.html', {
        'form': form,
        'memory': memory,
        'patient': memory.patient,
        'is_edit': True,
        'title': f"Edit Memory: {memory.title}",
    })


@role_required(['CAREGIVER', 'ADMIN'])
def memory_delete_view(request, memory_id):
    """Caregiver deletes a life memory entry."""
    if request.user.is_superuser or request.user.role == 'ADMIN':
        memory = get_object_or_404(LifeMemory, id=memory_id)
    else:
        memory = get_object_or_404(LifeMemory, id=memory_id, patient__caregivers=request.user)

    patient_id = memory.patient.id
    if request.method == 'POST':
        title = memory.title
        memory.delete()
        messages.success(request, f"Deleted memory '{title}'.")
        return redirect('memories:caregiver_overview_patient', patient_id=patient_id)

    return render(request, 'memories/memory_confirm_delete.html', {
        'memory': memory,
        'title': f"Confirm Delete: {memory.title}",
    })
