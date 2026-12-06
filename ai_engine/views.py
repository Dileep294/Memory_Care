from django.http import JsonResponse, Http404
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_POST
from django.utils import timezone
from accounts.decorators import role_required
from patients.models import PatientProfile
from patients.views import get_caregiver_patient
from games.models import Game
from .models import DifficultyRecommendation, Alert
from .services.adaptive_difficulty import evaluate_adaptive_difficulty, WINDOW_SIZE


@role_required(['CAREGIVER', 'ADMIN', 'DOCTOR'])
def caregiver_adaptive_insights_view(request, patient_id=None):
    """
    Caregiver portal for inspecting explainable adaptive difficulty calibrations.
    Allows caregivers to review why cognitive exercises adjusted in difficulty.
    Includes explicit safety and ethical non-diagnostic disclaimers.
    """
    if patient_id is not None:
        patient = get_caregiver_patient(request.user, patient_id)
    else:
        req_id = request.GET.get('patient_id')
        if req_id:
            try:
                patient = get_caregiver_patient(request.user, int(req_id))
            except (ValueError, TypeError, Http404):
                patient = None
        else:
            patient = None

    if request.user.is_superuser or getattr(request.user, 'role', '') == 'ADMIN':
        managed_patients = PatientProfile.objects.all().select_related('user')
    else:
        managed_patients = request.user.managed_patients.all().select_related('user')

    if patient is None:
        if not managed_patients.exists():
            return render(request, 'ai_engine/adaptive_insights.html', {
                'managed_patients': [],
                'selected_patient': None,
                'recommendations': [],
                'has_patients': False,
                'title': 'Adaptive Difficulty Insights',
            })
        patient = managed_patients.first()

    recommendations = DifficultyRecommendation.objects.filter(
        patient=patient
    ).select_related('game').order_by('-created_at')[:30]

    return render(request, 'ai_engine/adaptive_insights.html', {
        'managed_patients': managed_patients,
        'selected_patient': patient,
        'has_patients': True,
        'recommendations': recommendations,
        'title': f"Adaptive Insights: {patient.full_name}",
    })


@role_required(['CAREGIVER', 'ADMIN', 'DOCTOR'])
def adaptive_recommendation_api_view(request):
    """
    JSON API to query the latest recommendation or evaluate on-the-fly.
    GET /ai/api/recommendation/?patient_id=X&game_id=Y
    """
    patient_id = request.GET.get('patient_id')
    game_id = request.GET.get('game_id')

    if not patient_id or not game_id:
        return JsonResponse({'status': 'error', 'message': 'patient_id and game_id required.'}, status=400)

    try:
        patient = get_caregiver_patient(request.user, int(patient_id))
        game = get_object_or_404(Game, id=int(game_id), is_active=True)
    except (ValueError, TypeError, Http404):
        return JsonResponse({'status': 'error', 'message': 'Patient or game not found/unauthorized.'}, status=404)

    latest_rec = DifficultyRecommendation.objects.filter(
        patient=patient,
        game=game
    ).order_by('-created_at').first()

    if latest_rec:
        return JsonResponse({
            'status': 'success',
            'patient_id': patient.id,
            'game_id': game.id,
            'game_title': game.title,
            'current_difficulty': latest_rec.current_difficulty,
            'recommended_difficulty': latest_rec.recommended_difficulty,
            'decision': latest_rec.decision,
            'reason_code': latest_rec.reason_code,
            'explanation': latest_rec.explanation,
            'created_at': latest_rec.created_at.isoformat(),
        })

    return JsonResponse({
        'status': 'success',
        'patient_id': patient.id,
        'game_id': game.id,
        'game_title': game.title,
        'current_difficulty': game.difficulty_level,
        'recommended_difficulty': game.difficulty_level,
        'decision': 'MAINTAIN',
        'reason_code': 'INSUFFICIENT_HISTORY',
        'explanation': 'Baseline gathering in progress. Playing at default level.',
    })


@require_POST
@role_required(['CAREGIVER', 'ADMIN', 'DOCTOR'])
def mark_alert_read_view(request, alert_id):
    """Marks an alert as read by the authorized caregiver."""
    alert = get_object_or_404(Alert, id=alert_id)
    # Security check: ensures requesting caregiver manages this patient
    get_caregiver_patient(request.user, alert.patient_id)
    alert.is_read = True
    alert.save(update_fields=['is_read'])
    return JsonResponse({'status': 'success', 'alert_id': alert.id, 'is_read': True})


@require_POST
@role_required(['CAREGIVER', 'ADMIN', 'DOCTOR'])
def resolve_alert_view(request, alert_id):
    """Marks an alert as resolved by the authorized caregiver."""
    alert = get_object_or_404(Alert, id=alert_id)
    get_caregiver_patient(request.user, alert.patient_id)
    alert.is_resolved = True
    alert.is_read = True
    alert.resolved_at = timezone.now()
    alert.save(update_fields=['is_resolved', 'is_read', 'resolved_at'])
    return JsonResponse({'status': 'success', 'alert_id': alert.id, 'is_resolved': True})

