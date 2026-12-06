import io
from datetime import timedelta
from django.test import TestCase, Client
from django.contrib.admin.sites import site
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from accounts.models import User as CustomUser
from patients.models import PatientProfile, CaregiverPatientRelationship
from games.models import Game, GameSession, ContentItem
from reminders.models import Reminder
from memories.models import FamiliarPerson, LifeMemory
from ai_engine.models import Alert, DifficultyRecommendation
from analytics.models import ProgressRecord
from ai_engine.admin import AlertAdmin

User = get_user_model()


class DjangoAdminCustomizationTests(TestCase):
    """Verifies admin registration, fieldsets, readonly fields, and security filters for all core models."""

    def test_all_models_registered_in_admin(self):
        registered_models = site._registry
        expected_models = [
            CustomUser,
            PatientProfile,
            CaregiverPatientRelationship,
            Game,
            GameSession,
            ContentItem,
            Reminder,
            FamiliarPerson,
            LifeMemory,
            Alert,
            DifficultyRecommendation,
            ProgressRecord,
        ]
        for model in expected_models:
            self.assertIn(
                model,
                registered_models,
                f"Model {model.__name__} must be registered in Django Admin site."
            )

    def test_admin_classes_have_fieldsets_and_filters(self):
        # 1. CustomUser
        user_admin = site._registry[CustomUser]
        self.assertTrue(len(user_admin.fieldsets) >= 4)
        self.assertIn('role', user_admin.list_filter)

        # 2. PatientProfile
        patient_admin = site._registry[PatientProfile]
        self.assertTrue(len(patient_admin.fieldsets) >= 4)
        self.assertIn('created_at', patient_admin.readonly_fields)
        self.assertIn('dementia_stage', patient_admin.list_filter)

        # 3. GameSession
        session_admin = site._registry[GameSession]
        self.assertIn('session_date', session_admin.readonly_fields)
        self.assertIn('game', session_admin.list_filter)

        # 4. ContentItem
        content_admin = site._registry[ContentItem]
        self.assertTrue(len(content_admin.fieldsets) >= 2)
        self.assertIn('category', content_admin.list_filter)

        # 5. Reminder
        reminder_admin = site._registry[Reminder]
        self.assertIn('created_at', reminder_admin.readonly_fields)
        self.assertIn('status', reminder_admin.list_filter)

        # 6. Alert
        alert_admin = site._registry[Alert]
        self.assertIn('created_at', alert_admin.readonly_fields)
        self.assertIn('dedup_key', alert_admin.readonly_fields)
        self.assertIn('mark_as_resolved', alert_admin.actions)

        # 7. ProgressRecord
        progress_admin = site._registry[ProgressRecord]
        self.assertIn('created_at', progress_admin.readonly_fields)
        self.assertIn('reminder_adherence_percentage', progress_admin.readonly_fields)

    def test_admin_actions_mark_as_resolved_and_read(self):
        admin_obj = site._registry[Alert]
        patient_user = User.objects.create_user(
            username='alert_test_patient',
            email='alert_p@example.com',
            password='Password123!',
            role=User.Role.PATIENT,
        )
        profile = PatientProfile.objects.create(
            user=patient_user,
            age=72,
            emergency_contact_name='Caregiver',
            emergency_contact_number='+91 9876543210'
        )
        alert = Alert.objects.create(
            patient=profile,
            alert_type=Alert.AlertType.MISSED_MEDICATION,
            title='Test Med Missed',
            description='Test description',
            severity=Alert.Severity.WARNING,
            is_read=False,
            is_resolved=False,
        )

        # Test mark_as_read
        queryset = Alert.objects.filter(id=alert.id)
        admin_obj.mark_as_read(None, queryset)
        alert.refresh_from_db()
        self.assertTrue(alert.is_read)
        self.assertFalse(alert.is_resolved)

        # Test mark_as_resolved
        admin_obj.mark_as_resolved(None, queryset)
        alert.refresh_from_db()
        self.assertTrue(alert.is_resolved)
        self.assertTrue(alert.is_read)

    def test_admin_access_control(self):
        client = Client()
        caregiver = User.objects.create_user(
            username='regular_caregiver_admin_test',
            email='reg_caregiver@example.com',
            password='Password123!',
            role=User.Role.CAREGIVER,
            is_staff=False,
        )
        staff_admin = User.objects.create_user(
            username='staff_admin_test',
            email='staff_admin@example.com',
            password='Password123!',
            role=User.Role.ADMIN,
            is_staff=True,
            is_superuser=True,
        )

        # Unauthenticated access redirects to admin login
        resp = client.get('/admin/')
        self.assertIn(resp.status_code, [302, 403])

        # Non-staff caregiver cannot access admin interface
        client.force_login(caregiver)
        resp = client.get('/admin/')
        # Django admin redirects non-staff users or shows login with next param
        self.assertIn(resp.status_code, [302, 403])

        # Staff admin can access admin dashboard
        client.force_login(staff_admin)
        resp = client.get('/admin/')
        self.assertEqual(resp.status_code, 200)

        # Staff admin can access content management
        resp = client.get('/admin/games/contentitem/')
        self.assertEqual(resp.status_code, 200)


class SeedDemoDataCommandTests(TestCase):
    """Tests sample data generation, idempotency, safety barriers, and reset mechanisms."""

    def test_seed_demo_data_generates_all_components(self):
        out = io.StringIO()
        call_command('seed_demo_data', stdout=out)
        output = out.getvalue()
        self.assertIn("MemoryCare Demonstration Data Seeded Successfully", output)

        # Verify demo caregivers
        rumi = User.objects.get(username='rumi_caregiver')
        deepak = User.objects.get(username='deepak_caregiver')
        anita = User.objects.get(username='anita_caregiver')
        self.assertEqual(rumi.role, User.Role.CAREGIVER)
        self.assertEqual(deepak.role, User.Role.CAREGIVER)
        self.assertEqual(anita.role, User.Role.CAREGIVER)

        # Verify doctors & admin
        dr_sarma = User.objects.get(username='dr_sarma')
        admin_demo = User.objects.get(username='admin_demo')
        self.assertEqual(dr_sarma.role, User.Role.DOCTOR)
        self.assertEqual(admin_demo.role, User.Role.ADMIN)
        self.assertTrue(admin_demo.is_staff)

        # Verify patients and caregiver links
        hemanta = PatientProfile.objects.get(user__username='hemanta_borah')
        meera = PatientProfile.objects.get(user__username='meera_borah')
        ramen = PatientProfile.objects.get(user__username='ramen_saikia')
        pranita = PatientProfile.objects.get(user__username='pranita_saikia')
        bhaben = PatientProfile.objects.get(user__username='bhaben_roy')

        # Rumi manages Hemanta and Meera
        self.assertIn(rumi, hemanta.caregivers.all())
        self.assertIn(rumi, meera.caregivers.all())
        self.assertNotIn(rumi, ramen.caregivers.all())

        # Deepak manages Ramen and Pranita
        self.assertIn(deepak, ramen.caregivers.all())
        self.assertIn(deepak, pranita.caregivers.all())
        self.assertNotIn(deepak, hemanta.caregivers.all())

        # Verify Reminiscence memories & familiar people
        self.assertTrue(FamiliarPerson.objects.filter(patient=hemanta).exists())
        self.assertTrue(LifeMemory.objects.filter(patient=hemanta).exists())

        # Verify reminders
        self.assertTrue(Reminder.objects.filter(patient=hemanta).exists())
        self.assertTrue(Reminder.objects.filter(patient=ramen).exists())

        # Verify Game sessions & Progress records across past 14 days
        hemanta_sessions = GameSession.objects.filter(patient=hemanta)
        self.assertTrue(hemanta_sessions.count() >= 14)

        hemanta_records = ProgressRecord.objects.filter(patient=hemanta)
        self.assertTrue(hemanta_records.count() >= 14)

        # Verify alerts and adaptive recommendations
        self.assertTrue(Alert.objects.filter(patient=ramen).exists())
        self.assertTrue(Alert.objects.filter(patient=hemanta).exists())
        self.assertTrue(DifficultyRecommendation.objects.filter(patient=hemanta).exists())

    def test_seed_demo_data_is_idempotent(self):
        # First run
        call_command('seed_demo_data')
        first_user_count = User.objects.filter(email__endswith='@demo.memorycare.local').count()
        first_session_count = GameSession.objects.filter(patient__user__email__endswith='@demo.memorycare.local').count()
        first_reminder_count = Reminder.objects.filter(patient__user__email__endswith='@demo.memorycare.local').count()

        # Second run should not create duplicate users, sessions, or reminders
        call_command('seed_demo_data')
        second_user_count = User.objects.filter(email__endswith='@demo.memorycare.local').count()
        second_session_count = GameSession.objects.filter(patient__user__email__endswith='@demo.memorycare.local').count()
        second_reminder_count = Reminder.objects.filter(patient__user__email__endswith='@demo.memorycare.local').count()

        self.assertEqual(first_user_count, second_user_count)
        self.assertEqual(first_session_count, second_session_count)
        self.assertEqual(first_reminder_count, second_reminder_count)

    def test_reset_safety_without_confirm(self):
        call_command('seed_demo_data')
        before_count = User.objects.filter(email__endswith='@demo.memorycare.local').count()
        self.assertTrue(before_count > 0)

        out = io.StringIO()
        call_command('seed_demo_data', reset=True, confirm=False, stdout=out)
        self.assertIn("Safety Warning", out.getvalue())

        after_count = User.objects.filter(email__endswith='@demo.memorycare.local').count()
        self.assertEqual(before_count, after_count, "Running --reset without --confirm must not delete records.")

    def test_reset_with_confirm_only_purges_demo_records(self):
        # Create non-demo real patient
        real_user = User.objects.create_user(
            username='real_caregiver',
            email='real.caregiver@hospital.org',
            password='RealPassword123!',
            role=User.Role.CAREGIVER,
        )

        call_command('seed_demo_data')
        demo_count = User.objects.filter(email__endswith='@demo.memorycare.local').count()
        self.assertTrue(demo_count > 0)

        # Reset with confirmation
        out = io.StringIO()
        call_command('seed_demo_data', reset=True, confirm=True, stdout=out)
        self.assertIn("Demo data successfully purged", out.getvalue())

        # Demo records purged
        self.assertEqual(User.objects.filter(email__endswith='@demo.memorycare.local').count(), 0)

        # Non-demo real account must remain completely untouched
        self.assertTrue(User.objects.filter(id=real_user.id).exists())


class CrossCaregiverIsolationWithDemoDataTests(TestCase):
    """Verifies that demo caregivers can only access their assigned patients."""

    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo_data')

    def setUp(self):
        self.client = Client()
        self.rumi = User.objects.get(username='rumi_caregiver')
        self.deepak = User.objects.get(username='deepak_caregiver')
        self.hemanta = PatientProfile.objects.get(user__username='hemanta_borah')
        self.meera = PatientProfile.objects.get(user__username='meera_borah')
        self.ramen = PatientProfile.objects.get(user__username='ramen_saikia')
        self.pranita = PatientProfile.objects.get(user__username='pranita_saikia')

    def test_rumi_can_access_own_patients_but_not_deepaks(self):
        self.client.force_login(self.rumi)

        # Rumi can view Hemanta
        resp = self.client.get(reverse('patients:detail', args=[self.hemanta.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Hemanta Borah")

        # Rumi can view Meera
        resp = self.client.get(reverse('patients:detail', args=[self.meera.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Meera Borah")

        # Rumi attempting to access Deepak's patient Ramen is rejected with 404
        resp = self.client.get(reverse('patients:detail', args=[self.ramen.id]))
        self.assertEqual(resp.status_code, 404)

        # Rumi attempting to access Deepak's patient Pranita is rejected with 404
        resp = self.client.get(reverse('patients:detail', args=[self.pranita.id]))
        self.assertEqual(resp.status_code, 404)

    def test_deepak_can_access_own_patients_but_not_rumis(self):
        self.client.force_login(self.deepak)

        # Deepak can view Ramen
        resp = self.client.get(reverse('patients:detail', args=[self.ramen.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Ramen Saikia")

        # Deepak attempting to access Rumi's patient Hemanta is rejected with 404
        resp = self.client.get(reverse('patients:detail', args=[self.hemanta.id]))
        self.assertEqual(resp.status_code, 404)

    def test_demo_analytics_dashboard_telemetry(self):
        self.client.force_login(self.rumi)

        # Analytics dashboard for Hemanta loads successfully with telemetry
        resp = self.client.get(reverse('analytics:patient_dashboard', args=[self.hemanta.id]))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Hemanta Borah")
        # Ensure chart data and summary context are passed
        self.assertIn('summary', resp.context)
        self.assertIn('chart_data_json', resp.context)
        self.assertTrue(resp.context['summary']['total_games_played'] > 0)
