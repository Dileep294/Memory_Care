"""
Patient-Specific Performance Trend Analysis Service.
Compares each patient's recent cognitive and adherence telemetry solely against
their own historical baseline.

Safety & Ethics:
- Patients are NEVER compared against one another or clinical population norms.
- Minimum data thresholds are strictly enforced to avoid false alarms from single flukes.
"""

from datetime import timedelta, date
from django.db import models
from django.utils import timezone
from games.models import GameSession
from reminders.models import Reminder


MINIMUM_BASELINE_SESSIONS = 3


def calculate_patient_baseline(patient, end_before_days=7, window_days=30, min_sessions=MINIMUM_BASELINE_SESSIONS):
    """
    Computes a patient's personal rolling historical baseline prior to the recent evaluation window.
    """
    today = timezone.localdate()
    baseline_end = today - timedelta(days=end_before_days)
    baseline_start = baseline_end - timedelta(days=window_days)

    # 1. Historical Game Sessions
    sessions = list(GameSession.objects.filter(
        patient=patient,
        completion_status=GameSession.CompletionStatus.COMPLETED,
        session_date__date__gte=baseline_start,
        session_date__date__lte=baseline_end
    ).order_by('session_date'))

    # If recent historical window is small, fall back to all earlier sessions
    if len(sessions) < min_sessions:
        sessions = list(GameSession.objects.filter(
            patient=patient,
            completion_status=GameSession.CompletionStatus.COMPLETED,
            session_date__date__lte=baseline_end
        ).order_by('session_date'))

    has_sufficient_data = (len(sessions) >= min_sessions)

    if has_sufficient_data:
        scores = [s.percentage_score for s in sessions]
        mistakes = [s.mistakes_count for s in sessions]
        times = [s.time_taken_seconds for s in sessions]

        baseline_avg_score = round(sum(scores) / len(scores), 1)
        baseline_avg_mistakes = round(sum(mistakes) / len(mistakes), 1)
        baseline_avg_time = round(sum(times) / len(times), 1)

        # Baseline weekly session frequency
        days_span = max(7, (baseline_end - baseline_start).days)
        weeks_span = days_span / 7.0
        baseline_weekly_sessions = round(len(sessions) / weeks_span, 1)
    else:
        baseline_avg_score = 0.0
        baseline_avg_mistakes = 0.0
        baseline_avg_time = 0.0
        baseline_weekly_sessions = 0.0

    # 2. Historical Reminder Adherence
    historical_reminders = Reminder.objects.filter(
        patient=patient,
        reminder_datetime__date__lte=baseline_end
    )
    rem_done = historical_reminders.filter(status=Reminder.Status.DONE).count()
    rem_missed = historical_reminders.filter(status=Reminder.Status.MISSED).count()
    total_rem = rem_done + rem_missed
    baseline_reminder_adherence = round((rem_done / total_rem) * 100.0, 1) if total_rem > 0 else 0.0

    return {
        'patient': patient,
        'has_sufficient_data': has_sufficient_data,
        'sessions_count': len(sessions),
        'baseline_avg_score': baseline_avg_score,
        'baseline_avg_mistakes': baseline_avg_mistakes,
        'baseline_avg_time': baseline_avg_time,
        'baseline_weekly_sessions': baseline_weekly_sessions,
        'baseline_reminder_adherence': baseline_reminder_adherence,
        'reminders_count': total_rem,
    }


def analyze_patient_performance_trend(patient, recent_days=7, baseline_window_days=30):
    """
    Compares recent performance (last `recent_days`) strictly against the patient's own baseline.
    Computes percentage shifts, mistake trends, participation rate, and linear trend-line slope.
    """
    today = timezone.localdate()
    recent_start = today - timedelta(days=recent_days)

    baseline = calculate_patient_baseline(
        patient=patient,
        end_before_days=recent_days,
        window_days=baseline_window_days
    )

    # Recent Game Sessions
    recent_sessions = list(GameSession.objects.filter(
        patient=patient,
        completion_status=GameSession.CompletionStatus.COMPLETED,
        session_date__date__gte=recent_start
    ).order_by('session_date'))

    recent_sessions_count = len(recent_sessions)

    # Recent Reminders
    recent_reminders = Reminder.objects.filter(
        patient=patient,
        reminder_datetime__date__gte=recent_start
    )
    recent_done = recent_reminders.filter(status=Reminder.Status.DONE).count()
    recent_missed = recent_reminders.filter(status=Reminder.Status.MISSED).count()
    recent_total_rem = recent_done + recent_missed
    recent_adherence = round((recent_done / recent_total_rem) * 100.0, 1) if recent_total_rem > 0 else 0.0

    # If baseline is insufficient, return clear baseline-building state
    if not baseline['has_sufficient_data']:
        return {
            'patient': patient,
            'status': 'INSUFFICIENT_DATA',
            'explanation': (
                f"Personal baseline is still forming ({baseline['sessions_count']} of {MINIMUM_BASELINE_SESSIONS} "
                f"required historical sessions). No performance alerts will be raised until a steady personal baseline is recorded."
            ),
            'has_sufficient_data': False,
            'baseline': baseline,
            'recent_sessions_count': recent_sessions_count,
            'recent_avg_score': 0.0,
            'score_change_pct': 0.0,
            'has_significant_score_drop': False,
            'has_rising_mistakes': False,
            'has_engagement_drop': False,
            'trend_slope': 0.0,
        }

    # Evaluate Recent Metrics
    if recent_sessions:
        recent_scores = [s.percentage_score for s in recent_sessions]
        recent_mistakes = [s.mistakes_count for s in recent_sessions]
        recent_times = [s.time_taken_seconds for s in recent_sessions]

        recent_avg_score = round(sum(recent_scores) / len(recent_scores), 1)
        recent_avg_mistakes = round(sum(recent_mistakes) / len(recent_mistakes), 1)
        recent_avg_time = round(sum(recent_times) / len(recent_times), 1)

        # OLS Linear Regression Slope on recent scores: y = mx + b
        n = len(recent_scores)
        if n >= 2:
            x_vals = list(range(n))
            x_mean = sum(x_vals) / n
            y_mean = sum(recent_scores) / n
            denom = sum((x - x_mean) ** 2 for x in x_vals)
            if denom != 0:
                trend_slope = round(sum((x - x_mean) * (y - y_mean) for x, y in zip(x_vals, recent_scores)) / denom, 2)
            else:
                trend_slope = 0.0
        else:
            trend_slope = 0.0
    else:
        recent_avg_score = 0.0
        recent_avg_mistakes = 0.0
        recent_avg_time = 0.0
        trend_slope = 0.0

    # Delta Calculations
    b_score = baseline['baseline_avg_score']
    if b_score > 0 and recent_sessions_count > 0:
        score_change_pct = round(((recent_avg_score - b_score) / b_score) * 100.0, 1)
    else:
        score_change_pct = 0.0

    b_mistakes = max(0.5, baseline['baseline_avg_mistakes'])
    mistake_change_factor = round(recent_avg_mistakes / b_mistakes, 2) if recent_sessions_count > 0 else 1.0

    # Significant Performance Shifts:
    # Score drop >= 20% or point drop >= 20 from personal baseline
    has_significant_score_drop = bool(
        recent_sessions_count >= 2 and
        (score_change_pct <= -20.0 or (b_score - recent_avg_score) >= 20.0)
    )

    # Rising Mistakes Shift:
    # Recent mistakes >= 3.0 and at least double personal baseline
    has_rising_mistakes = bool(
        recent_sessions_count >= 2 and
        recent_avg_mistakes >= 3.0 and
        mistake_change_factor >= 2.0
    )

    # Engagement Drop:
    # Baseline shows regular activity (>= 2 sessions/wk), but 0 sessions in last 4+ days
    days_since_last_session = None
    latest_sess = GameSession.objects.filter(
        patient=patient,
        completion_status=GameSession.CompletionStatus.COMPLETED
    ).order_by('-session_date').first()
    if latest_sess:
        days_since_last_session = (today - latest_sess.session_date.date()).days

    has_engagement_drop = bool(
        baseline['sessions_count'] >= 3 and
        baseline['baseline_weekly_sessions'] >= 1.0 and
        (days_since_last_session is not None and days_since_last_session >= 4)
    )

    # Status Determination
    if has_significant_score_drop or has_rising_mistakes or has_engagement_drop:
        status = 'NEEDS_ATTENTION'
        explanation = (
            f"Recent trend differs from personal baseline: "
            f"Score change: {score_change_pct:+.1f}% (Recent avg: {recent_avg_score}%, Personal baseline: {b_score}%). "
            f"Caregiver check-in recommended to ensure patient comfort and calm pacing."
        )
    elif score_change_pct >= 5.0 and trend_slope >= 0:
        status = 'IMPROVING'
        explanation = (
            f"Personal performance is gently strengthening: "
            f"Score is up {score_change_pct:+.1f}% over personal baseline with steady engagement."
        )
    else:
        status = 'STABLE'
        explanation = (
            f"Performance and participation remain consistent with personal baseline "
            f"(Recent avg: {recent_avg_score}%, Personal baseline: {b_score}%)."
        )

    return {
        'patient': patient,
        'status': status,
        'explanation': explanation,
        'has_sufficient_data': True,
        'baseline': baseline,
        'recent_sessions_count': recent_sessions_count,
        'recent_avg_score': recent_avg_score,
        'recent_avg_mistakes': recent_avg_mistakes,
        'recent_avg_time': recent_avg_time,
        'score_change_pct': score_change_pct,
        'mistake_change_factor': mistake_change_factor,
        'has_significant_score_drop': has_significant_score_drop,
        'has_rising_mistakes': has_rising_mistakes,
        'has_engagement_drop': has_engagement_drop,
        'days_since_last_session': days_since_last_session,
        'recent_adherence': recent_adherence,
        'trend_slope': trend_slope,
    }
