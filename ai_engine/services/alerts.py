"""
Caregiver Alert Generation and Lifecycle Management Service.
Generates informational alerts for:
1. Missed medication reminders (Critical / Urgent)
2. Repeated missed daily routines (Warning / Attention)
3. Unusual drops in game engagement (Warning)
4. Significant changes in personal performance trends (Warning)

Safety Notice:
Alerts are informational prompts to support caregiving awareness.
They are NEVER clinical or medical diagnoses.
"""

from datetime import timedelta
from django.utils import timezone
from reminders.models import Reminder
from ai_engine.models import Alert
from .trend_analysis import analyze_patient_performance_trend


def create_patient_alert(patient, alert_type, title, description, severity=Alert.Severity.INFO, dedup_key=None, context_data=None):
    """
    Safely creates an Alert, strictly preventing duplicate active notifications.
    """
    if context_data is None:
        context_data = {}

    today = timezone.localdate()
    if not dedup_key:
        dedup_key = f"{patient.id}_{alert_type}_{today}"

    # Check for existing active (unresolved) alert with the same deduplication key
    existing = Alert.objects.filter(
        patient=patient,
        dedup_key=dedup_key,
        is_resolved=False
    ).first()

    if existing:
        return existing

    # Also avoid flooding identical alert types within 24 hours if unresolved
    cutoff = timezone.now() - timedelta(hours=24)
    recent_same_type = Alert.objects.filter(
        patient=patient,
        alert_type=alert_type,
        is_resolved=False,
        created_at__gte=cutoff
    ).first()

    if recent_same_type and alert_type in [Alert.AlertType.ENGAGEMENT_DROP, Alert.AlertType.PERFORMANCE_SHIFT]:
        return recent_same_type

    alert = Alert.objects.create(
        patient=patient,
        alert_type=alert_type,
        title=title,
        description=description,
        severity=severity,
        dedup_key=dedup_key,
        context_data=context_data,
        is_read=False,
        is_resolved=False
    )
    return alert


def evaluate_and_generate_alerts(patient):
    """
    Evaluates clinical reminders and personal cognitive trends to generate actionable alerts.
    """
    today = timezone.localdate()
    now = timezone.now()
    generated = []

    # -------------------------------------------------------------
    # 1. Missed Medication Reminders (High / Critical Severity)
    # -------------------------------------------------------------
    recent_missed_meds = Reminder.objects.filter(
        patient=patient,
        category=Reminder.Category.MEDICATION,
        status=Reminder.Status.MISSED,
        reminder_datetime__gte=now - timedelta(days=3)
    ).order_by('-reminder_datetime')

    for rem in recent_missed_meds:
        dedup_key = f"med_missed_{rem.id}_{rem.reminder_datetime.strftime('%Y%m%d%H%M')}"
        time_str = timezone.localtime(rem.reminder_datetime).strftime('%b %d at %I:%M %p')
        alert = create_patient_alert(
            patient=patient,
            alert_type=Alert.AlertType.MISSED_MEDICATION,
            title=f"Missed Medication: {rem.title}",
            description=(
                f"Medication '{rem.title}' scheduled for {time_str} was marked as missed. "
                f"Please verify with {patient.full_name} or assist them with their dosage schedule."
            ),
            severity=Alert.Severity.CRITICAL,
            dedup_key=dedup_key,
            context_data={'reminder_id': rem.id, 'category': 'MEDICATION', 'scheduled_time': rem.reminder_datetime.isoformat()}
        )
        if alert:
            generated.append(alert)

    # -------------------------------------------------------------
    # 2. Repeated Missed Daily Routines & Appointments (Warning)
    # -------------------------------------------------------------
    recent_missed_routines = Reminder.objects.filter(
        patient=patient,
        category__in=[Reminder.Category.ROUTINE, Reminder.Category.APPOINTMENT],
        status=Reminder.Status.MISSED,
        reminder_datetime__gte=now - timedelta(days=7)
    )
    missed_count = recent_missed_routines.count()
    if missed_count >= 2:
        week_str = today.strftime('%Y_W%W')
        dedup_key = f"routines_missed_{patient.id}_{week_str}"
        alert = create_patient_alert(
            patient=patient,
            alert_type=Alert.AlertType.REPEATED_MISSED_ROUTINES,
            title=f"Repeated Missed Daily Routines ({missed_count} missed)",
            description=(
                f"{patient.full_name} has missed {missed_count} scheduled daily routines or appointments over the past week. "
                f"Consider checking their daily rhythm or adjusting reminder times to match their morning/evening alertness."
            ),
            severity=Alert.Severity.WARNING,
            dedup_key=dedup_key,
            context_data={'missed_count': missed_count, 'window_days': 7}
        )
        if alert:
            generated.append(alert)

    # -------------------------------------------------------------
    # 3. Personal Performance Trend & Engagement Drop
    # -------------------------------------------------------------
    trend = analyze_patient_performance_trend(patient, recent_days=7, baseline_window_days=30)

    # Engagement Drop Alert
    if trend.get('has_engagement_drop'):
        days_since = trend.get('days_since_last_session', 4)
        b_freq = trend['baseline']['baseline_weekly_sessions']
        dedup_key = f"engagement_drop_{patient.id}_{today}"
        alert = create_patient_alert(
            patient=patient,
            alert_type=Alert.AlertType.ENGAGEMENT_DROP,
            title="Unusual Drop in Cognitive Game Participation",
            description=(
                f"No cognitive game activity has been recorded for {days_since} days, compared to their usual "
                f"personal routine of ~{b_freq} sessions per week. A gentle invitation to play a familiar favorite "
                f"like Assam Cultural Match can help maintain social and mental engagement."
            ),
            severity=Alert.Severity.WARNING,
            dedup_key=dedup_key,
            context_data={'days_since_last': days_since, 'baseline_weekly_sessions': b_freq}
        )
        if alert:
            generated.append(alert)

    # Significant Performance Shift Alert
    if trend.get('has_significant_score_drop') or trend.get('has_rising_mistakes'):
        dedup_key = f"perf_shift_{patient.id}_{today}"
        shift_pct = trend.get('score_change_pct', 0.0)
        recent_avg = trend.get('recent_avg_score', 0.0)
        b_avg = trend['baseline']['baseline_avg_score']
        alert = create_patient_alert(
            patient=patient,
            alert_type=Alert.AlertType.PERFORMANCE_SHIFT,
            title="Change in Personal Performance Trend",
            description=(
                f"Recent game scores shifted by {shift_pct:+.1f}% (Recent avg: {recent_avg}%, Personal baseline: {b_avg}%). "
                f"This informational notice lets caregivers check if {patient.full_name} is experiencing temporary fatigue, "
                f"poor sleep, or eye strain. (Personalized comfort notice, not a medical diagnosis)."
            ),
            severity=Alert.Severity.WARNING,
            dedup_key=dedup_key,
            context_data={
                'score_change_pct': shift_pct,
                'recent_avg_score': recent_avg,
                'baseline_avg_score': b_avg,
                'has_rising_mistakes': trend.get('has_rising_mistakes', False)
            }
        )
        if alert:
            generated.append(alert)

    return generated


def mark_alert_read(alert_id, user=None):
    """Marks an alert as read by a caregiver."""
    try:
        alert = Alert.objects.get(id=alert_id)
        alert.is_read = True
        alert.save(update_fields=['is_read'])
        return alert
    except Alert.DoesNotExist:
        return None


def resolve_alert(alert_id, user=None):
    """Marks an alert as attended/resolved by a caregiver."""
    try:
        alert = Alert.objects.get(id=alert_id)
        alert.is_resolved = True
        alert.is_read = True
        alert.resolved_at = timezone.now()
        alert.save(update_fields=['is_resolved', 'is_read', 'resolved_at'])
        return alert
    except Alert.DoesNotExist:
        return None
