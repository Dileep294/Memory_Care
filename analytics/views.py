import json
from datetime import timedelta
from django.contrib import messages
from django.http import JsonResponse, Http404
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from accounts.decorators import role_required
from patients.models import PatientProfile
from patients.views import get_caregiver_patient
from .services import get_analytics_summary, get_chart_data


@role_required(['CAREGIVER', 'ADMIN', 'DOCTOR'])
def analytics_dashboard_view(request, patient_id=None):
    """
    Caregiver Analytics Dashboard:
    - Filters: Patient selector, Date range presets (7, 14, 30 days) or custom date range, Daily/Weekly view.
    - Metrics: Total games played, Daily & weekly average scores, Time spent, Mistakes, Medication adherence, Missed reminders.
    - Charts: Chart.js interactive charts for scores, activity, duration, mistakes, and adherence.
    - Security: Strictly restricted to patients linked to the authenticated caregiver (or all for Admin).
    """
    # 1. Select Target Patient with Security Gate
    if patient_id is not None:
        patient = get_caregiver_patient(request.user, patient_id)
    else:
        req_patient_id = request.GET.get('patient_id')
        if req_patient_id:
            try:
                patient = get_caregiver_patient(request.user, int(req_patient_id))
            except (ValueError, TypeError, Http404):
                patient = None
        else:
            patient = None

    # 2. Fetch Authorized Patients
    if request.user.is_superuser or getattr(request.user, 'role', '') == 'ADMIN':
        managed_patients = PatientProfile.objects.all().select_related('user')
    else:
        managed_patients = request.user.managed_patients.all().select_related('user')

    if patient is None:
        if not managed_patients.exists():
            return render(request, 'analytics/dashboard.html', {
                'managed_patients': [],
                'selected_patient': None,
                'has_patients': False,
                'title': 'Cognitive & Clinical Analytics',
            })
        patient = managed_patients.first()

    # 3. Parse Date Range Filters
    today = timezone.localdate()
    range_param = request.GET.get('range', '14')
    start_date_param = request.GET.get('start_date')
    end_date_param = request.GET.get('end_date')
    selected_view = request.GET.get('view', 'daily')
    if selected_view not in ['daily', 'weekly']:
        selected_view = 'daily'

    if start_date_param and end_date_param:
        try:
            start_date = timezone.datetime.strptime(start_date_param, '%Y-%m-%d').date()
            end_date = timezone.datetime.strptime(end_date_param, '%Y-%m-%d').date()
            selected_range = 'custom'
        except (ValueError, TypeError):
            start_date = today - timedelta(days=13)
            end_date = today
            selected_range = '14'
    else:
        days_offset = {'7': 6, '14': 13, '30': 29}.get(range_param, 13)
        start_date = today - timedelta(days=days_offset)
        end_date = today
        selected_range = range_param if range_param in ['7', '14', '30'] else '14'

    # 4. Compute Analytics & Chart Telemetry
    summary = get_analytics_summary(patient, start_date=start_date, end_date=end_date)
    chart_data = get_chart_data(summary)

    # 5. AI Engine: Evaluate Alerts & Generate Recommendations
    from ai_engine.services.alerts import evaluate_and_generate_alerts
    from ai_engine.services.recommendations import get_personalized_game_recommendations
    from ai_engine.models import Alert

    evaluate_and_generate_alerts(patient)
    active_alerts = Alert.objects.filter(patient=patient, is_resolved=False).order_by('-created_at')
    resolved_alerts = Alert.objects.filter(patient=patient, is_resolved=True).order_by('-created_at')[:5]
    game_recommendations = get_personalized_game_recommendations(patient, limit=3)

    return render(request, 'analytics/dashboard.html', {
        'managed_patients': managed_patients,
        'selected_patient': patient,
        'has_patients': True,
        'summary': summary,
        'chart_data_json': json.dumps(chart_data),
        'selected_range': selected_range,
        'selected_view': selected_view,
        'start_date': start_date.isoformat(),
        'end_date': end_date.isoformat(),
        'active_alerts': active_alerts,
        'resolved_alerts': resolved_alerts,
        'game_recommendations': game_recommendations,
        'title': f"Analytics: {patient.full_name}",
    })


@role_required(['CAREGIVER', 'ADMIN', 'DOCTOR'])
def chart_data_api_view(request):
    """
    JSON API endpoint returning Chart.js telemetry:
    GET /analytics/api/chart-data/?patient_id=X&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD&range=14
    """
    patient_id = request.GET.get('patient_id')
    if not patient_id:
        return JsonResponse({'status': 'error', 'message': 'patient_id is required.'}, status=400)

    try:
        patient = get_caregiver_patient(request.user, int(patient_id))
    except (ValueError, TypeError, Http404):
        return JsonResponse({'status': 'error', 'message': 'Patient not found or unauthorized.'}, status=404)

    today = timezone.localdate()
    range_param = request.GET.get('range', '14')
    start_date_param = request.GET.get('start_date')
    end_date_param = request.GET.get('end_date')

    if start_date_param and end_date_param:
        try:
            start_date = timezone.datetime.strptime(start_date_param, '%Y-%m-%d').date()
            end_date = timezone.datetime.strptime(end_date_param, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            start_date = today - timedelta(days=13)
            end_date = today
    else:
        days_offset = {'7': 6, '14': 13, '30': 29}.get(range_param, 13)
        start_date = today - timedelta(days=days_offset)
        end_date = today

    summary = get_analytics_summary(patient, start_date=start_date, end_date=end_date)
    chart_data = get_chart_data(summary)

    return JsonResponse({
        'status': 'success',
        'patient_id': patient.id,
        'patient_name': patient.full_name,
        'start_date': start_date.isoformat(),
        'end_date': end_date.isoformat(),
        'data': chart_data,
        'summary': {
            'total_games_played': summary['total_games_played'],
            'daily_average_score': summary['daily_average_score'],
            'weekly_average_score': summary['weekly_average_score'],
            'total_time_spent_seconds': summary['total_time_spent_seconds'],
            'formatted_time': summary['formatted_time'],
            'total_mistakes': summary['total_mistakes'],
            'overall_reminder_adherence': summary['overall_reminder_adherence'],
            'med_adherence_percentage': summary['med_adherence_percentage'],
        }
    })
