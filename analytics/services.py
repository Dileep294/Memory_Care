"""
Analytics aggregation and statistics service for MemoryCare.
Aggregates GameSession and Reminder models into ProgressRecord and compiles
caregiver dashboard metrics and Chart.js telemetry.
"""

from datetime import timedelta, date
from django.db import models
from django.utils import timezone
from games.models import GameSession, Game
from reminders.models import Reminder
from .models import ProgressRecord


def aggregate_daily_progress(patient, target_date):
    """
    Aggregates GameSession and Reminder activity for a given patient on a specific date.
    Uses update_or_create to prevent duplicate records for the same patient and date.
    """
    if isinstance(target_date, str):
        target_date = date.fromisoformat(target_date)

    # 1. GameSession Aggregations
    sessions = GameSession.objects.filter(
        patient=patient,
        session_date__date=target_date
    )
    games_played = sessions.count()

    if games_played > 0:
        avg_score_raw = sessions.aggregate(models.Avg('score'))['score__avg'] or 0.0
        average_score = round(float(avg_score_raw), 1)
        total_time_spent = sessions.aggregate(models.Sum('time_taken_seconds'))['time_taken_seconds__sum'] or 0
        total_mistakes = sessions.aggregate(models.Sum('mistakes_count'))['mistakes_count__sum'] or 0
    else:
        average_score = 0.0
        total_time_spent = 0
        total_mistakes = 0

    # 2. Reminder Aggregations
    reminders = Reminder.objects.filter(
        patient=patient,
        reminder_datetime__date=target_date
    )
    reminders_completed = reminders.filter(status=Reminder.Status.DONE).count()
    reminders_missed = reminders.filter(status=Reminder.Status.MISSED).count()
    total_due = reminders_completed + reminders_missed

    if total_due > 0:
        reminder_adherence_percentage = round((reminders_completed / total_due) * 100.0, 1)
    else:
        reminder_adherence_percentage = 0.0

    # 3. Prevent Duplicates with update_or_create
    record, _ = ProgressRecord.objects.update_or_create(
        patient=patient,
        date=target_date,
        defaults={
            'games_played': games_played,
            'average_score': average_score,
            'total_time_spent': total_time_spent,
            'total_mistakes': total_mistakes,
            'reminders_completed': reminders_completed,
            'reminders_missed': reminders_missed,
            'reminder_adherence_percentage': reminder_adherence_percentage,
        }
    )
    return record


def sync_patient_progress_range(patient, start_date, end_date):
    """
    Ensures all dates in the range that have sessions or reminders
    are compiled into ProgressRecord rows.
    """
    if isinstance(start_date, str):
        start_date = date.fromisoformat(start_date)
    if isinstance(end_date, str):
        end_date = date.fromisoformat(end_date)

    # Find distinct dates with session or reminder activity
    session_dates = set(
        GameSession.objects.filter(
            patient=patient,
            session_date__date__range=(start_date, end_date)
        ).values_list('session_date__date', flat=True)
    )

    reminder_dates = set(
        Reminder.objects.filter(
            patient=patient,
            reminder_datetime__date__range=(start_date, end_date)
        ).values_list('reminder_datetime__date', flat=True)
    )

    active_dates = session_dates.union(reminder_dates)

    # Sync all active dates
    for d in active_dates:
        aggregate_daily_progress(patient, d)

    # Also ensure start_date and end_date exist if they were specifically queried
    if start_date not in active_dates and start_date <= end_date:
        aggregate_daily_progress(patient, start_date)
    if end_date not in active_dates and end_date >= start_date:
        aggregate_daily_progress(patient, end_date)


def get_analytics_summary(patient, start_date=None, end_date=None):
    """
    Computes complete dashboard analytics for a patient over a date range:
    1. Total games played.
    2. Daily and weekly average scores.
    3. Time spent playing games.
    4. Game-wise performance.
    5. Mistake trends.
    6. Medication reminder adherence.
    7. Missed reminders.
    8. Overall activity summaries.
    """
    today = timezone.localdate()
    if end_date is None:
        end_date = today
    elif isinstance(end_date, str):
        end_date = date.fromisoformat(end_date)

    if start_date is None:
        start_date = end_date - timedelta(days=13)  # Default last 14 days
    elif isinstance(start_date, str):
        start_date = date.fromisoformat(start_date)

    if start_date > end_date:
        start_date, end_date = end_date, start_date

    # Ensure records are up-to-date
    sync_patient_progress_range(patient, start_date, end_date)

    # 1. Fetch ProgressRecords in range
    records = list(ProgressRecord.objects.filter(
        patient=patient,
        date__range=(start_date, end_date)
    ).order_by('date'))

    # Fill in date sequence so charts have continuous axes
    record_map = {r.date: r for r in records}
    continuous_records = []
    curr = start_date
    while curr <= end_date:
        if curr in record_map:
            continuous_records.append(record_map[curr])
        else:
            # Ephemeral 0-record for days without activity
            continuous_records.append(ProgressRecord(
                patient=patient,
                date=curr,
                games_played=0,
                average_score=0.0,
                total_time_spent=0,
                total_mistakes=0,
                reminders_completed=0,
                reminders_missed=0,
                reminder_adherence_percentage=0.0
            ))
        curr += timedelta(days=1)

    # 2. Overall Aggregates
    total_games_played = sum(r.games_played for r in continuous_records)
    total_time_spent_seconds = sum(r.total_time_spent for r in continuous_records)
    total_mistakes = sum(r.total_mistakes for r in continuous_records)
    total_reminders_completed = sum(r.reminders_completed for r in continuous_records)
    total_reminders_missed = sum(r.reminders_missed for r in continuous_records)

    # Average score across days where games were actually played
    played_days = [r for r in continuous_records if r.games_played > 0]
    if played_days:
        daily_average_score = round(sum(r.average_score for r in played_days) / len(played_days), 1)
    else:
        daily_average_score = 0.0

    # Overall Reminder Adherence
    total_reminders = total_reminders_completed + total_reminders_missed
    if total_reminders > 0:
        overall_reminder_adherence = round((total_reminders_completed / total_reminders) * 100.0, 1)
    else:
        overall_reminder_adherence = 0.0

    # 3. Weekly Aggregations
    # Group continuous_records by ISO year & week
    weekly_groups = {}
    for r in continuous_records:
        year, week_num, _ = r.date.isocalendar()
        key = (year, week_num)
        if key not in weekly_groups:
            weekly_groups[key] = {
                'year': year,
                'week': week_num,
                'records': [],
                'start_date': r.date,
                'end_date': r.date
            }
        weekly_groups[key]['records'].append(r)
        weekly_groups[key]['end_date'] = r.date

    weekly_summaries = []
    for key, data in sorted(weekly_groups.items()):
        w_records = data['records']
        w_played = [r for r in w_records if r.games_played > 0]
        w_avg_score = round(sum(r.average_score for r in w_played) / len(w_played), 1) if w_played else 0.0
        w_games = sum(r.games_played for r in w_records)
        w_time = sum(r.total_time_spent for r in w_records)
        w_completed = sum(r.reminders_completed for r in w_records)
        w_missed = sum(r.reminders_missed for r in w_records)
        w_total_rem = w_completed + w_missed
        w_adh = round((w_completed / w_total_rem) * 100.0, 1) if w_total_rem > 0 else 0.0

        label = f"Wk {data['week']} ({data['start_date'].strftime('%b %d')} - {data['end_date'].strftime('%b %d')})"
        weekly_summaries.append({
            'label': label,
            'week_num': data['week'],
            'year': data['year'],
            'start_date': data['start_date'],
            'end_date': data['end_date'],
            'games_played': w_games,
            'average_score': w_avg_score,
            'total_time_seconds': w_time,
            'reminders_completed': w_completed,
            'reminders_missed': w_missed,
            'reminder_adherence': w_adh,
        })

    # Overall weekly average score
    active_weeks = [w for w in weekly_summaries if w['games_played'] > 0]
    if active_weeks:
        overall_weekly_avg_score = round(sum(w['average_score'] for w in active_weeks) / len(active_weeks), 1)
    else:
        overall_weekly_avg_score = 0.0

    # 4. Game-Wise Performance
    sessions_in_range = GameSession.objects.filter(
        patient=patient,
        session_date__date__range=(start_date, end_date)
    ).select_related('game')

    game_stats = {}
    for sess in sessions_in_range:
        g = sess.game
        if g.id not in game_stats:
            game_stats[g.id] = {
                'game_title': g.title,
                'game_slug': g.slug,
                'category': g.get_category_display(),
                'sessions_count': 0,
                'total_score': 0,
                'total_time_seconds': 0,
                'total_mistakes': 0,
            }
        game_stats[g.id]['sessions_count'] += 1
        game_stats[g.id]['total_score'] += sess.score
        game_stats[g.id]['total_time_seconds'] += sess.time_taken_seconds
        game_stats[g.id]['total_mistakes'] += sess.mistakes_count

    game_performance = []
    for g_id, g_info in game_stats.items():
        count = g_info['sessions_count']
        game_performance.append({
            'title': g_info['game_title'],
            'slug': g_info['game_slug'],
            'category': g_info['category'],
            'sessions_count': count,
            'average_score': round(g_info['total_score'] / count, 1) if count > 0 else 0.0,
            'average_time_seconds': round(g_info['total_time_seconds'] / count) if count > 0 else 0,
            'total_mistakes': g_info['total_mistakes'],
        })
    game_performance.sort(key=lambda x: x['sessions_count'], reverse=True)

    # 5. Medication-Specific Reminder Adherence
    med_reminders = Reminder.objects.filter(
        patient=patient,
        category=Reminder.Category.MEDICATION,
        reminder_datetime__date__range=(start_date, end_date)
    )
    med_completed = med_reminders.filter(status=Reminder.Status.DONE).count()
    med_missed = med_reminders.filter(status=Reminder.Status.MISSED).count()
    total_med = med_completed + med_missed
    if total_med > 0:
        med_adherence_percentage = round((med_completed / total_med) * 100.0, 1)
    else:
        med_adherence_percentage = 0.0

    # 6. Missed Reminders Detail List
    missed_reminders_list = list(Reminder.objects.filter(
        patient=patient,
        status=Reminder.Status.MISSED,
        reminder_datetime__date__range=(start_date, end_date)
    ).order_by('-reminder_datetime')[:10])

    # Format time spent
    hours = total_time_spent_seconds // 3600
    minutes = (total_time_spent_seconds % 3600) // 60
    if hours > 0:
        formatted_time = f"{hours}h {minutes}m"
    else:
        formatted_time = f"{minutes}m"

    # Engagement Level Evaluation
    if total_games_played >= 10:
        engagement_status = "Highly Active 🌟"
        engagement_badge = "success"
    elif total_games_played >= 4:
        engagement_status = "Consistent Practice 🌿"
        engagement_badge = "primary"
    elif total_games_played > 0:
        engagement_status = "Gentle Engagement 🌸"
        engagement_badge = "warning"
    else:
        engagement_status = "Needs Encouragement 💬"
        engagement_badge = "secondary"

    return {
        'patient': patient,
        'start_date': start_date,
        'end_date': end_date,
        'total_games_played': total_games_played,
        'daily_average_score': daily_average_score,
        'weekly_average_score': overall_weekly_avg_score,
        'total_time_spent_seconds': total_time_spent_seconds,
        'formatted_time': formatted_time,
        'total_mistakes': total_mistakes,
        'total_reminders_completed': total_reminders_completed,
        'total_reminders_missed': total_reminders_missed,
        'overall_reminder_adherence': overall_reminder_adherence,
        'med_completed': med_completed,
        'med_missed': med_missed,
        'med_adherence_percentage': med_adherence_percentage,
        'engagement_status': engagement_status,
        'engagement_badge': engagement_badge,
        'continuous_records': continuous_records,
        'weekly_summaries': weekly_summaries,
        'game_performance': game_performance,
        'missed_reminders_list': missed_reminders_list,
    }


def get_chart_data(summary):
    """
    Formats summary records into clean JSON structures for Chart.js.
    """
    records = summary['continuous_records']
    weekly = summary['weekly_summaries']

    return {
        'daily_labels': [r.date.strftime('%b %d') for r in records],
        'daily_dates': [r.date.isoformat() for r in records],
        'daily_scores': [r.average_score for r in records],
        'games_played': [r.games_played for r in records],
        'time_taken_minutes': [r.total_time_minutes for r in records],
        'mistakes': [r.total_mistakes for r in records],
        'reminders_completed': [r.reminders_completed for r in records],
        'reminders_missed': [r.reminders_missed for r in records],
        'reminder_adherence': [r.reminder_adherence_percentage for r in records],
        'weekly_labels': [w['label'] for w in weekly],
        'weekly_scores': [w['average_score'] for w in weekly],
        'weekly_games': [w['games_played'] for w in weekly],
        'weekly_adherence': [w['reminder_adherence'] for w in weekly],
    }
