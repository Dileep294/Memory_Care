from django.contrib import messages
from django.http import Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from accounts.decorators import role_required
from patients.models import PatientProfile
from .forms import ReminderForm
from .models import Reminder


def get_caregiver_reminder(user, reminder_id):
    """
    Security gate: Fetches reminder only if it belongs to a patient managed by this caregiver.
    Admins / superusers can access all reminders.
    """
    if user.is_superuser or getattr(user, 'role', '') == 'ADMIN':
        return get_object_or_404(Reminder, id=reminder_id)
    return get_object_or_404(Reminder, id=reminder_id, patient__caregivers=user)


# ==========================================
# CAREGIVER ENDPOINTS
# ==========================================

@role_required(['CAREGIVER', 'ADMIN'])
def reminder_list_view(request):
    """Caregiver overview: View and track all reminders for linked patients."""
    if request.user.is_superuser or request.user.role == 'ADMIN':
        patients = PatientProfile.objects.all()
        reminders = Reminder.objects.all().select_related('patient', 'patient__user')
    else:
        patients = request.user.managed_patients.all()
        reminders = Reminder.objects.filter(patient__in=patients).select_related('patient', 'patient__user')

    # Automatically flag expired pending reminders as MISSED
    now = timezone.now()
    reminders.filter(status=Reminder.Status.PENDING, reminder_datetime__lt=now).update(
        status=Reminder.Status.MISSED, updated_at=now
    )

    # Optional filtering by patient, category, or status
    patient_filter = request.GET.get('patient')
    category_filter = request.GET.get('category')
    status_filter = request.GET.get('status')

    if patient_filter:
        reminders = reminders.filter(patient_id=patient_filter)
    if category_filter:
        reminders = reminders.filter(category=category_filter)
    if status_filter:
        reminders = reminders.filter(status=status_filter)

    # Metrics
    total_count = reminders.count()
    done_count = reminders.filter(status=Reminder.Status.DONE).count()
    pending_count = reminders.filter(status=Reminder.Status.PENDING).count()
    missed_count = reminders.filter(status=Reminder.Status.MISSED).count()

    return render(request, 'reminders/caregiver_reminder_list.html', {
        'reminders': reminders,
        'patients': patients,
        'selected_patient': patient_filter,
        'selected_category': category_filter,
        'selected_status': status_filter,
        'total_count': total_count,
        'done_count': done_count,
        'pending_count': pending_count,
        'missed_count': missed_count,
        'title': 'Reminders & Schedules',
    })


@role_required(['CAREGIVER', 'ADMIN'])
def reminder_create_view(request):
    """Caregiver schedules a new reminder for a linked patient."""
    preselected_patient_id = request.GET.get('patient_id')

    if request.method == 'POST':
        form = ReminderForm(request.user, request.POST)
        if form.is_valid():
            reminder = form.save(commit=False)
            reminder.created_by = request.user
            reminder.save()
            messages.success(request, f"Reminder '{reminder.title}' scheduled for {reminder.patient.full_name}!")
            return redirect('reminders:caregiver_list')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        initial = {}
        if preselected_patient_id:
            initial['patient'] = preselected_patient_id
        # Default datetime to 1 hour from now
        initial['reminder_datetime'] = (timezone.localtime() + timezone.timedelta(hours=1)).strftime('%Y-%m-%dT%H:00')
        form = ReminderForm(request.user, initial=initial)

    return render(request, 'reminders/reminder_form.html', {
        'form': form,
        'is_edit': False,
        'title': 'Create New Reminder',
    })


@role_required(['CAREGIVER', 'ADMIN'])
def reminder_edit_view(request, reminder_id):
    """Caregiver edits an existing reminder."""
    reminder = get_caregiver_reminder(request.user, reminder_id)

    if request.method == 'POST':
        form = ReminderForm(request.user, request.POST, instance=reminder)
        if form.is_valid():
            form.save()
            messages.success(request, f"Reminder '{reminder.title}' has been updated.")
            return redirect('reminders:caregiver_list')
        else:
            messages.error(request, "Please check the highlighted errors.")
    else:
        form = ReminderForm(request.user, instance=reminder)

    return render(request, 'reminders/reminder_form.html', {
        'form': form,
        'reminder': reminder,
        'is_edit': True,
        'title': f"Edit Reminder: {reminder.title}",
    })


@role_required(['CAREGIVER', 'ADMIN'])
def reminder_delete_view(request, reminder_id):
    """Caregiver deletes a reminder."""
    reminder = get_caregiver_reminder(request.user, reminder_id)

    if request.method == 'POST':
        title = reminder.title
        reminder.delete()
        messages.success(request, f"Reminder '{title}' was deleted successfully.")
        return redirect('reminders:caregiver_list')

    return render(request, 'reminders/reminder_confirm_delete.html', {
        'reminder': reminder,
        'title': f"Delete Reminder: {reminder.title}",
    })


# ==========================================
# PATIENT ENDPOINTS ("MY TODAY")
# ==========================================

@role_required(['PATIENT', 'ADMIN'])
def my_today_view(request):
    """
    Accessible "My Today" daily schedule page for elderly patients.
    High legibility, calm palette, clear status badges, and large Done buttons.
    """
    # Resolve PatientProfile
    if hasattr(request.user, 'patient_profile'):
        patient = request.user.patient_profile
    elif request.user.is_superuser:
        patient = PatientProfile.objects.first()
        if not patient:
            messages.info(request, "Please enroll at least one patient first.")
            return redirect('patients:create')
    else:
        messages.error(request, "No patient profile associated with this account.")
        return redirect('core:home')

    # Update any past pending reminders to missed
    now = timezone.now()
    Reminder.objects.filter(
        patient=patient,
        status=Reminder.Status.PENDING,
        reminder_datetime__lt=now
    ).update(status=Reminder.Status.MISSED, updated_at=now)

    # Filter today's reminders in local timezone
    today = timezone.localdate()
    today_reminders = Reminder.objects.filter(
        patient=patient,
        reminder_datetime__date=today
    ).order_by('reminder_datetime')

    medications = today_reminders.filter(category=Reminder.Category.MEDICATION)
    appointments = today_reminders.filter(category=Reminder.Category.APPOINTMENT)
    routines = today_reminders.filter(category=Reminder.Category.ROUTINE)

    # Upcoming future appointments
    future_appointments = Reminder.objects.filter(
        patient=patient,
        category=Reminder.Category.APPOINTMENT,
        reminder_datetime__gt=now
    ).exclude(id__in=appointments.values_list('id', flat=True))[:3]

    return render(request, 'reminders/my_today.html', {
        'patient': patient,
        'today': today,
        'medications': medications,
        'appointments': appointments,
        'routines': routines,
        'future_appointments': future_appointments,
        'title': "My Today - Routine & Medications",
    })


def reminder_complete_view(request, reminder_id):
    """
    Patient (or Caregiver) marks a reminder complete with a single action.
    Triggers recurrence without duplication and returns warm, reassuring feedback.
    """
    if not request.user.is_authenticated:
        return redirect('accounts:login')

    # Security check: User must be either the assigned patient or an authorized caregiver
    if getattr(request.user, 'role', '') == 'PATIENT':
        reminder = get_object_or_404(Reminder, id=reminder_id, patient__user=request.user)
    elif request.user.is_superuser or getattr(request.user, 'role', '') == 'ADMIN':
        reminder = get_object_or_404(Reminder, id=reminder_id)
    else:
        reminder = get_object_or_404(Reminder, id=reminder_id, patient__caregivers=request.user)

    if request.method == 'POST' or request.GET.get('confirm') == '1':
        next_instance = reminder.mark_as_done()

        # Update daily clinical progress telemetry in real-time
        try:
            from analytics.services import aggregate_daily_progress
            aggregate_daily_progress(reminder.patient, timezone.localdate())
        except Exception:
            pass

        if reminder.category == Reminder.Category.MEDICATION:
            messages.success(request, f"🌟 Wonderful job! You took your medicine '{reminder.title}'. Take good care!")
        else:
            messages.success(request, f"🌟 Excellent! '{reminder.title}' has been marked complete.")

        # Redirect back to caller's relevant view
        if getattr(request.user, 'role', '') == 'PATIENT':
            return redirect('reminders:today')
        return redirect('reminders:caregiver_list')

    # If GET, redirect back safely
    if getattr(request.user, 'role', '') == 'PATIENT':
        return redirect('reminders:today')
    return redirect('reminders:caregiver_list')
