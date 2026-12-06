import json
from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from patients.models import PatientProfile, CaregiverPatientRelationship
from games.models import Game, GameSession
from reminders.models import Reminder
from analytics.models import ProgressRecord
from analytics.services import (
    aggregate_daily_progress,
    sync_patient_progress_range,
    get_analytics_summary,
    get_chart_data
)

User = get_user_model()


class ProgressRecordModelTests(TestCase):
    """Tests ProgressRecord model creation, formatting properties, and duplicate prevention."""

    def setUp(self):
        self.patient_user = User.objects.create_user(username='pt_model', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.patient_user,
            age=72,
            emergency_contact_name='Caregiver',
            emergency_contact_number='1234567890'
        )

    def test_progress_record_creation_and_properties(self):
        record = ProgressRecord.objects.create(
            patient=self.patient,
            date=date(2026, 11, 20),
            games_played=3,
            average_score=92.5,
            total_time_spent=150,  # 2m 30s
            total_mistakes=2,
            reminders_completed=4,
            reminders_missed=1,
            reminder_adherence_percentage=80.0
        )
        self.assertEqual(record.games_played, 3)
        self.assertEqual(record.average_score, 92.5)
        self.assertEqual(record.total_time_minutes, 2.5)
        self.assertEqual(record.formatted_time_spent, "2m 30s")
        self.assertIn('92.5%', str(record))

    def test_formatted_time_spent_hours(self):
        record = ProgressRecord.objects.create(
            patient=self.patient,
            date=date(2026, 11, 21),
            total_time_spent=3750  # 1h 2m 30s -> "1h 2m"
        )
        self.assertEqual(record.formatted_time_spent, "1h 2m")

    def test_duplicate_record_prevention(self):
        """Tests that unique_together = ('patient', 'date') prevents duplicate records for same day."""
        target_date = date(2026, 11, 20)
        ProgressRecord.objects.create(
            patient=self.patient,
            date=target_date,
            games_played=2
        )
        with self.assertRaises(IntegrityError):
            ProgressRecord.objects.create(
                patient=self.patient,
                date=target_date,
                games_played=5
            )


class AnalyticsAggregationServiceTests(TestCase):
    """
    Tests aggregation calculations against known sample data:
    - Games played and average score
    - Time spent and mistakes
    - Reminder completion & adherence percentage
    - Duplicate prevention via update_or_create
    - Weekly aggregation & grouping
    - Medication-specific adherence isolation
    """

    def setUp(self):
        self.caregiver_user = User.objects.create_user(username='cg_agg', password='pw', role=User.Role.CAREGIVER)
        self.patient_user = User.objects.create_user(username='pt_agg', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.patient_user,
            age=75,
            emergency_contact_name='Ananya',
            emergency_contact_number='9876543210'
        )
        CaregiverPatientRelationship.objects.create(
            caregiver=self.caregiver_user,
            patient=self.patient
        )

        # Games
        self.game_memory = Game.objects.create(
            title='Assam Cultural Match',
            slug='assam-cultural-match',
            category=Game.Category.MEMORY,
            is_active=True
        )
        self.game_recall = Game.objects.create(
            title='Who Is This?',
            slug='who-is-this',
            category=Game.Category.RECALL,
            is_active=True
        )

    def test_daily_progress_aggregation_with_known_data(self):
        """Verifies mathematical correctness of daily aggregation against known sample data."""
        test_date = date(2026, 11, 15)
        dt1 = timezone.make_aware(timezone.datetime.combine(test_date, timezone.datetime.min.time()) + timedelta(hours=10))
        dt2 = timezone.make_aware(timezone.datetime.combine(test_date, timezone.datetime.min.time()) + timedelta(hours=14))

        # Game sessions:
        # Session 1: score=90, time=40s, mistakes=1
        # Session 2: score=100, time=60s, mistakes=0
        # Expected: games=2, avg_score=95.0, total_time=100s, mistakes=1
        GameSession.objects.create(
            patient=self.patient,
            game=self.game_memory,
            score=90,
            max_score=100,
            time_taken_seconds=40,
            mistakes_count=1,
            session_date=dt1
        )
        GameSession.objects.create(
            patient=self.patient,
            game=self.game_recall,
            score=100,
            max_score=100,
            time_taken_seconds=60,
            mistakes_count=0,
            session_date=dt2
        )

        # Reminders on test_date:
        # 3 DONE, 1 MISSED -> total=4, adherence = 3/4 * 100 = 75.0%
        rem_dt = timezone.make_aware(timezone.datetime.combine(test_date, timezone.datetime.min.time()) + timedelta(hours=9))
        for i in range(3):
            Reminder.objects.create(
                patient=self.patient,
                title=f"Reminder {i}",
                category=Reminder.Category.MEDICATION,
                reminder_datetime=rem_dt,
                status=Reminder.Status.DONE,
                created_by=self.caregiver_user
            )
        Reminder.objects.create(
            patient=self.patient,
            title="Missed Routine",
            category=Reminder.Category.ROUTINE,
            reminder_datetime=rem_dt,
            status=Reminder.Status.MISSED,
            created_by=self.caregiver_user
        )

        # Run aggregation
        record = aggregate_daily_progress(self.patient, test_date)

        self.assertEqual(record.games_played, 2)
        self.assertEqual(record.average_score, 95.0)
        self.assertEqual(record.total_time_spent, 100)
        self.assertEqual(record.total_mistakes, 1)
        self.assertEqual(record.reminders_completed, 3)
        self.assertEqual(record.reminders_missed, 1)
        self.assertEqual(record.reminder_adherence_percentage, 75.0)

    def test_duplicate_aggregation_call_updates_without_duplicate_records(self):
        """Tests that calling aggregate_daily_progress multiple times updates the single row."""
        test_date = date(2026, 11, 16)
        dt = timezone.make_aware(timezone.datetime.combine(test_date, timezone.datetime.min.time()) + timedelta(hours=10))

        GameSession.objects.create(
            patient=self.patient,
            game=self.game_memory,
            score=80,
            time_taken_seconds=30,
            mistakes_count=2,
            session_date=dt
        )

        # Call twice
        rec1 = aggregate_daily_progress(self.patient, test_date)
        rec2 = aggregate_daily_progress(self.patient, test_date)

        self.assertEqual(rec1.id, rec2.id)
        self.assertEqual(ProgressRecord.objects.filter(patient=self.patient, date=test_date).count(), 1)

    def test_empty_day_aggregation(self):
        """Tests that days with zero activity aggregate with 0s and no division-by-zero errors."""
        empty_date = date(2026, 11, 17)
        record = aggregate_daily_progress(self.patient, empty_date)
        self.assertEqual(record.games_played, 0)
        self.assertEqual(record.average_score, 0.0)
        self.assertEqual(record.total_time_spent, 0)
        self.assertEqual(record.reminder_adherence_percentage, 0.0)

    def test_weekly_calculations_and_grouping(self):
        """Tests weekly aggregation summary calculations over multiple days."""
        # Day 1: Nov 10 (Tuesday) -> score 90
        # Day 2: Nov 12 (Thursday) -> score 80
        # Expected weekly avg: 85.0
        d1 = date(2026, 11, 10)
        d2 = date(2026, 11, 12)
        dt1 = timezone.make_aware(timezone.datetime.combine(d1, timezone.datetime.min.time()) + timedelta(hours=10))
        dt2 = timezone.make_aware(timezone.datetime.combine(d2, timezone.datetime.min.time()) + timedelta(hours=10))

        GameSession.objects.create(patient=self.patient, game=self.game_memory, score=90, session_date=dt1)
        GameSession.objects.create(patient=self.patient, game=self.game_memory, score=80, session_date=dt2)

        summary = get_analytics_summary(self.patient, start_date=date(2026, 11, 9), end_date=date(2026, 11, 15))

        self.assertEqual(summary['total_games_played'], 2)
        self.assertEqual(summary['daily_average_score'], 85.0)
        self.assertGreaterEqual(len(summary['weekly_summaries']), 1)
        w1 = summary['weekly_summaries'][0]
        self.assertEqual(w1['games_played'], 2)
        self.assertEqual(w1['average_score'], 85.0)

    def test_medication_specific_adherence_calculation(self):
        """Tests that medication adherence is accurately separated from appointments and routines."""
        d = date(2026, 11, 18)
        dt = timezone.make_aware(timezone.datetime.combine(d, timezone.datetime.min.time()) + timedelta(hours=8))

        # 2 Medication Done, 0 Medication Missed -> 100%
        Reminder.objects.create(patient=self.patient, title="BP Med", category=Reminder.Category.MEDICATION, reminder_datetime=dt, status=Reminder.Status.DONE, created_by=self.caregiver_user)
        Reminder.objects.create(patient=self.patient, title="Diabetes Med", category=Reminder.Category.MEDICATION, reminder_datetime=dt, status=Reminder.Status.DONE, created_by=self.caregiver_user)

        # 1 Routine Missed (should not taint medication adherence percentage)
        Reminder.objects.create(patient=self.patient, title="Walk", category=Reminder.Category.ROUTINE, reminder_datetime=dt, status=Reminder.Status.MISSED, created_by=self.caregiver_user)

        summary = get_analytics_summary(self.patient, start_date=d, end_date=d)
        self.assertEqual(summary['med_completed'], 2)
        self.assertEqual(summary['med_missed'], 0)
        self.assertEqual(summary['med_adherence_percentage'], 100.0)
        # Overall includes routine: 2 done, 1 missed = 66.7%
        self.assertEqual(summary['overall_reminder_adherence'], 66.7)

    def test_game_wise_performance_breakdown(self):
        """Tests individual game stats calculation."""
        d = date(2026, 11, 19)
        dt = timezone.make_aware(timezone.datetime.combine(d, timezone.datetime.min.time()) + timedelta(hours=11))

        GameSession.objects.create(patient=self.patient, game=self.game_memory, score=95, time_taken_seconds=50, mistakes_count=1, session_date=dt)
        GameSession.objects.create(patient=self.patient, game=self.game_recall, score=85, time_taken_seconds=30, mistakes_count=2, session_date=dt)

        summary = get_analytics_summary(self.patient, start_date=d, end_date=d)
        perf_map = {p['title']: p for p in summary['game_performance']}

        self.assertIn('Assam Cultural Match', perf_map)
        self.assertEqual(perf_map['Assam Cultural Match']['sessions_count'], 1)
        self.assertEqual(perf_map['Assam Cultural Match']['average_score'], 95.0)

        self.assertIn('Who Is This?', perf_map)
        self.assertEqual(perf_map['Who Is This?']['sessions_count'], 1)
        self.assertEqual(perf_map['Who Is This?']['average_score'], 85.0)


class CaregiverAnalyticsDashboardViewTests(TestCase):
    """
    Tests caregiver dashboard views:
    - Authorization & linked patient display
    - Cross-patient security & data isolation
    - Date filtering (7, 14, 30 days & custom)
    - Empty data handling
    - Patient role blocking
    """

    def setUp(self):
        self.client = Client()

        # Caregiver A & Patient A
        self.caregiver_a = User.objects.create_user(username='cg_view_a', password='pw', role=User.Role.CAREGIVER)
        self.patient_user_a = User.objects.create_user(username='pt_view_a', password='pw', role=User.Role.PATIENT)
        self.patient_a = PatientProfile.objects.create(
            user=self.patient_user_a,
            age=71,
            emergency_contact_name='Caregiver A',
            emergency_contact_number='1111111111'
        )
        CaregiverPatientRelationship.objects.create(caregiver=self.caregiver_a, patient=self.patient_a)

        # Caregiver B & Patient B
        self.caregiver_b = User.objects.create_user(username='cg_view_b', password='pw', role=User.Role.CAREGIVER)
        self.patient_user_b = User.objects.create_user(username='pt_view_b', password='pw', role=User.Role.PATIENT)
        self.patient_b = PatientProfile.objects.create(
            user=self.patient_user_b,
            age=78,
            emergency_contact_name='Caregiver B',
            emergency_contact_number='2222222222'
        )
        CaregiverPatientRelationship.objects.create(caregiver=self.caregiver_b, patient=self.patient_b)

        # Game
        self.game = Game.objects.create(title='Assam Match', slug='assam-match', is_active=True)

    def test_caregiver_access_linked_patient_dashboard(self):
        """Tests that logged-in caregiver can view analytics for their linked patient."""
        self.client.force_login(self.caregiver_a)
        response = self.client.get(reverse('analytics:patient_dashboard', kwargs={'patient_id': self.patient_a.id}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Cognitive & Adherence Analytics')
        self.assertContains(response, self.patient_a.full_name)
        self.assertContains(response, 'metric-games-played')
        self.assertContains(response, 'scoreChart')

    def test_cross_patient_data_isolation_enforced(self):
        """Security: Caregiver B must NOT be able to access Caregiver A's patient analytics (returns 404)."""
        self.client.force_login(self.caregiver_b)
        response = self.client.get(reverse('analytics:patient_dashboard', kwargs={'patient_id': self.patient_a.id}))
        self.assertEqual(response.status_code, 404)

    def test_patient_role_blocked_from_caregiver_analytics(self):
        """Patients should be forbidden from accessing the caregiver analytics portal (redirected to dashboard)."""
        self.client.force_login(self.patient_user_a)
        response = self.client.get(reverse('analytics:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('accounts:dashboard_redirect'), target_status_code=302)

    def test_unauthenticated_redirects_to_login(self):
        response = self.client.get(reverse('analytics:dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/accounts/login/', response.url)

    def test_date_range_filtering(self):
        """Tests that passing date range filters records correctly."""
        self.client.force_login(self.caregiver_a)

        # 7-day filter
        response_7 = self.client.get(reverse('analytics:dashboard') + '?range=7')
        self.assertEqual(response_7.status_code, 200)
        self.assertEqual(response_7.context['selected_range'], '7')

        # Custom date filter
        response_custom = self.client.get(reverse('analytics:dashboard') + '?start_date=2026-11-01&end_date=2026-11-10')
        self.assertEqual(response_custom.status_code, 200)
        self.assertEqual(response_custom.context['start_date'], '2026-11-01')
        self.assertEqual(response_custom.context['end_date'], '2026-11-10')

    def test_empty_patient_analytics_graceful_rendering(self):
        """Tests that a patient with no sessions or reminders displays clean zero state without crashing."""
        self.client.force_login(self.caregiver_a)
        response = self.client.get(reverse('analytics:patient_dashboard', kwargs={'patient_id': self.patient_a.id}))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['summary']['total_games_played'], 0)
        self.assertEqual(response.context['summary']['daily_average_score'], 0.0)
        self.assertContains(response, 'All clear!')

    def test_caregiver_with_zero_patients(self):
        """Tests that caregiver with 0 patients sees the friendly enrollment notice."""
        cg_empty = User.objects.create_user(username='cg_empty', password='pw', role=User.Role.CAREGIVER)
        self.client.force_login(cg_empty)
        response = self.client.get(reverse('analytics:dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'No Patients Under Your Care Yet')


class ChartDataAPITests(TestCase):
    """Tests the JSON API endpoint for Chart.js telemetry."""

    def setUp(self):
        self.client = Client()
        self.caregiver = User.objects.create_user(username='cg_api', password='pw', role=User.Role.CAREGIVER)
        self.other_caregiver = User.objects.create_user(username='cg_other', password='pw', role=User.Role.CAREGIVER)
        self.patient_user = User.objects.create_user(username='pt_api', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.patient_user,
            age=70,
            emergency_contact_name='Bikash',
            emergency_contact_number='9999999999'
        )
        CaregiverPatientRelationship.objects.create(caregiver=self.caregiver, patient=self.patient)

    def test_chart_data_api_success(self):
        """Tests successful JSON payload generation for Chart.js."""
        self.client.force_login(self.caregiver)
        response = self.client.get(reverse('analytics:chart_data_api') + f"?patient_id={self.patient.id}&range=7")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['patient_id'], self.patient.id)
        self.assertIn('daily_labels', data['data'])
        self.assertIn('daily_scores', data['data'])
        self.assertIn('games_played', data['data'])
        self.assertIn('time_taken_minutes', data['data'])
        self.assertIn('reminder_adherence', data['data'])

    def test_chart_data_api_cross_caregiver_isolation(self):
        """Security: Unauthorized caregiver querying chart data receives 404."""
        self.client.force_login(self.other_caregiver)
        response = self.client.get(reverse('analytics:chart_data_api') + f"?patient_id={self.patient.id}")
        self.assertEqual(response.status_code, 404)

    def test_chart_data_api_missing_patient_id(self):
        self.client.force_login(self.caregiver)
        response = self.client.get(reverse('analytics:chart_data_api'))
        self.assertEqual(response.status_code, 400)
