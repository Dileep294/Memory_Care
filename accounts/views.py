from django.contrib import messages
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .forms import AccessibleLoginForm, PatientRegistrationForm, CaregiverRegistrationForm
from .models import User
from .decorators import role_required


def login_view(request):
    """Accessible login view with role-based post-login redirection."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard_redirect')

    if request.method == 'POST':
        form = AccessibleLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            display_name = user.first_name if user.first_name else user.username
            messages.success(request, f"Welcome back, {display_name}!")
            next_url = request.GET.get('next') or request.POST.get('next')
            if next_url and next_url != request.path:
                return redirect(next_url)
            return redirect('accounts:dashboard_redirect')
        else:
            messages.error(request, "Incorrect username or password. Please check and try again.")
    else:
        form = AccessibleLoginForm()

    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    """Safely log the user out and redirect with a warm reassurance."""
    auth_logout(request)
    messages.info(request, "You have been safely signed out. Have a peaceful and restful day.")
    return redirect('core:home')


def patient_register_view(request):
    """Patient registration view."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard_redirect')

    if request.method == 'POST':
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(request, f"Welcome to MemoryCare, {user.first_name or user.username}! Your safe space is ready.")
            return redirect('accounts:patient_dashboard')
        else:
            messages.error(request, "Please fix the highlighted errors below.")
    else:
        form = PatientRegistrationForm()

    return render(request, 'accounts/register_patient.html', {'form': form})


def caregiver_register_view(request):
    """Caregiver registration view."""
    if request.user.is_authenticated:
        return redirect('accounts:dashboard_redirect')

    if request.method == 'POST':
        form = CaregiverRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(request, f"Welcome, {user.first_name or user.username}. Thank you for supporting your loved one.")
            return redirect('accounts:caregiver_dashboard')
        else:
            messages.error(request, "Please fix the highlighted errors below.")
    else:
        form = CaregiverRegistrationForm()

    return render(request, 'accounts/register_caregiver.html', {'form': form})


@login_required
def dashboard_redirect_view(request):
    """Central routing dispatcher: redirects authenticated users to their role-specific dashboard."""
    role = request.user.role

    if role == User.Role.PATIENT:
        return redirect('accounts:patient_dashboard')
    elif role == User.Role.CAREGIVER:
        return redirect('accounts:caregiver_dashboard')
    elif role == User.Role.DOCTOR:
        return redirect('accounts:doctor_dashboard')
    elif role == User.Role.ADMIN or request.user.is_superuser:
        return redirect('/admin/')

    return redirect('core:home')


@role_required([User.Role.PATIENT, User.Role.ADMIN])
def patient_dashboard_view(request):
    """Dementia-friendly patient dashboard with high-contrast, large touch-friendly actions."""
    return render(request, 'accounts/dashboard_patient.html', {
        'user': request.user,
        'title': 'My Daily Space',
    })


@role_required([User.Role.CAREGIVER, User.Role.ADMIN])
def caregiver_dashboard_view(request):
    """Caregiver command center for monitoring loved ones, daily reminders, and albums."""
    from django.utils import timezone
    from patients.models import PatientProfile
    from games.models import GameSession
    from reminders.models import Reminder
    from ai_engine.models import Alert

    if request.user.is_superuser or request.user.role == 'ADMIN':
        patients = PatientProfile.objects.all().select_related('user')
    else:
        patients = request.user.managed_patients.all().select_related('user')

    today = timezone.localdate()

    # Real-time patient activity telemetry
    recent_sessions = GameSession.objects.filter(
        patient__in=patients
    ).select_related('patient', 'game', 'patient__user').order_by('-session_date')[:10]

    today_sessions = GameSession.objects.filter(
        patient__in=patients,
        session_date__date=today
    )
    total_games_today = today_sessions.count()

    today_reminders = Reminder.objects.filter(
        patient__in=patients,
        reminder_datetime__date=today
    ).select_related('patient', 'patient__user').order_by('reminder_datetime')

    active_alerts = Alert.objects.filter(
        patient__in=patients,
        is_resolved=False
    ).select_related('patient', 'patient__user').order_by('-created_at')[:5]

    return render(request, 'accounts/dashboard_caregiver.html', {
        'user': request.user,
        'patients': patients,
        'recent_sessions': recent_sessions,
        'today_sessions': today_sessions,
        'total_games_today': total_games_today,
        'today_reminders': today_reminders,
        'active_alerts': active_alerts,
        'today': today,
        'title': 'Caregiver Portal',
    })


@role_required([User.Role.DOCTOR, User.Role.ADMIN])
def doctor_dashboard_view(request):
    """Doctor clinical portal for observing cognitive progression and assessment logs."""
    return render(request, 'accounts/dashboard_doctor.html', {
        'user': request.user,
        'title': 'Clinical Overview',
    })
