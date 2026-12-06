from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from patients.models import PatientProfile, CaregiverPatientRelationship
from reminders.models import Reminder

User = get_user_model()


class ReminderModelTests(TestCase):
    """Tests Reminder model creation, categories, repeat patterns, and validation."""

    def setUp(self):
        self.caregiver = User.objects.create_user(username='cg_user', password='pw', role=User.Role.CAREGIVER)
        self.patient_user = User.objects.create_user(username='pt_user', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.patient_user, age=73, emergency_contact_name='Caregiver', emergency_contact_number='123'
        )

    def test_reminder_creation_and_str(self):
        dt = timezone.now() + timedelta(hours=2)
        reminder = Reminder.objects.create(
            patient=self.patient,
            category=Reminder.Category.MEDICATION,
            title='Morning Blood Pressure Pill',
            description='Take 1 tablet with warm water after breakfast',
            reminder_datetime=dt,
            repeat_pattern=Reminder.RepeatPattern.DAILY,
            created_by=self.caregiver
        )
        self.assertEqual(reminder.category, 'MEDICATION')
        self.assertEqual(reminder.status, Reminder.Status.PENDING)
        self.assertIn('Morning Blood Pressure Pill', str(reminder))
        self.assertIn('Medication', str(reminder))

    def test_all_three_categories(self):
        dt = timezone.now() + timedelta(hours=1)
        r_med = Reminder.objects.create(
            patient=self.patient, category=Reminder.Category.MEDICATION, title='Amlodipine',
            reminder_datetime=dt, created_by=self.caregiver
        )
        r_appt = Reminder.objects.create(
            patient=self.patient, category=Reminder.Category.APPOINTMENT, title='Dr. Sarmah Checkup',
            reminder_datetime=dt, created_by=self.caregiver
        )
        r_routine = Reminder.objects.create(
            patient=self.patient, category=Reminder.Category.ROUTINE, title='Tea garden walk',
            reminder_datetime=dt, created_by=self.caregiver
        )
        self.assertEqual(r_med.category, 'MEDICATION')
        self.assertEqual(r_appt.category, 'APPOINTMENT')
        self.assertEqual(r_routine.category, 'ROUTINE')

    def test_all_repeat_patterns(self):
        dt = timezone.now() + timedelta(hours=1)
        for pattern in [Reminder.RepeatPattern.ONCE, Reminder.RepeatPattern.DAILY, Reminder.RepeatPattern.WEEKLY, Reminder.RepeatPattern.CUSTOM]:
            r = Reminder.objects.create(
                patient=self.patient, title=f"Task {pattern}", reminder_datetime=dt,
                repeat_pattern=pattern, created_by=self.caregiver
            )
            self.assertEqual(r.repeat_pattern, pattern)

    def test_validation_requires_reminder_datetime(self):
        reminder = Reminder(
            patient=self.patient,
            title='No Date',
            reminder_datetime=None,
            created_by=self.caregiver
        )
        with self.assertRaises(ValidationError):
            reminder.clean()


class CompletionAndRecurrenceTests(TestCase):
    """Tests completion status updates, recurring reminders, and duplicate prevention."""

    def setUp(self):
        self.caregiver = User.objects.create_user(username='cg_user2', password='pw', role=User.Role.CAREGIVER)
        self.patient_user = User.objects.create_user(username='pt_user2', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.patient_user, age=70, emergency_contact_name='CG', emergency_contact_number='123'
        )

    def test_mark_as_done_updates_status_and_timestamp(self):
        dt = timezone.now()
        reminder = Reminder.objects.create(
            patient=self.patient,
            title='One-time Vitamin',
            reminder_datetime=dt,
            repeat_pattern=Reminder.RepeatPattern.ONCE,
            created_by=self.caregiver
        )
        reminder.mark_as_done()
        reminder.refresh_from_db()
        self.assertEqual(reminder.status, Reminder.Status.DONE)
        self.assertIsNotNone(reminder.completed_at)

    def test_daily_recurrence_creates_next_instance_without_duplicates(self):
        initial_dt = timezone.now()
        reminder = Reminder.objects.create(
            patient=self.patient,
            title='Daily BP Tablet',
            category=Reminder.Category.MEDICATION,
            reminder_datetime=initial_dt,
            repeat_pattern=Reminder.RepeatPattern.DAILY,
            created_by=self.caregiver
        )
        # Mark done generates tomorrow's instance
        next_r = reminder.mark_as_done()
        self.assertIsNotNone(next_r)
        self.assertEqual(next_r.status, Reminder.Status.PENDING)
        self.assertEqual(next_r.reminder_datetime, initial_dt + timedelta(days=1))

        # Attempting to generate recurrence again MUST NOT create a duplicate
        duplicate = reminder.generate_next_recurrence()
        self.assertNull_or_None = self.assertIsNone(duplicate)
        total_matching = Reminder.objects.filter(
            patient=self.patient,
            title='Daily BP Tablet',
            reminder_datetime=initial_dt + timedelta(days=1)
        ).count()
        self.assertEqual(total_matching, 1)

    def test_weekly_recurrence(self):
        initial_dt = timezone.now()
        reminder = Reminder.objects.create(
            patient=self.patient,
            title='Weekly Physiotherapy',
            category=Reminder.Category.ROUTINE,
            reminder_datetime=initial_dt,
            repeat_pattern=Reminder.RepeatPattern.WEEKLY,
            created_by=self.caregiver
        )
        next_r = reminder.mark_as_done()
        self.assertEqual(next_r.reminder_datetime, initial_dt + timedelta(weeks=1))


class MissedReminderLogicTests(TestCase):
    """Tests missed reminder detection and status updates."""

    def setUp(self):
        self.caregiver = User.objects.create_user(username='cg_user3', password='pw', role=User.Role.CAREGIVER)
        self.patient_user = User.objects.create_user(username='pt_user3', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.patient_user, age=75, emergency_contact_name='CG', emergency_contact_number='123'
        )

    def test_past_pending_reminder_marks_as_missed(self):
        past_dt = timezone.now() - timedelta(hours=3)
        reminder = Reminder.objects.create(
            patient=self.patient,
            title='Overdue Morning Walk',
            reminder_datetime=past_dt,
            status=Reminder.Status.PENDING,
            created_by=self.caregiver
        )
        updated = reminder.update_missed_status()
        self.assertTrue(updated)
        reminder.refresh_from_db()
        self.assertEqual(reminder.status, Reminder.Status.MISSED)

    def test_future_pending_reminder_stays_pending(self):
        future_dt = timezone.now() + timedelta(hours=4)
        reminder = Reminder.objects.create(
            patient=self.patient,
            title='Future Medicine',
            reminder_datetime=future_dt,
            status=Reminder.Status.PENDING,
            created_by=self.caregiver
        )
        updated = reminder.update_missed_status()
        self.assertFalse(updated)
        self.assertEqual(reminder.status, Reminder.Status.PENDING)


class CaregiverReminderManagementTests(TestCase):
    """Tests Caregiver CRUD, metrics, and isolation."""

    def setUp(self):
        self.client = Client()
        # Caregiver 1
        self.cg_1 = User.objects.create_user(username='caregiver_one', password='Password123!', role=User.Role.CAREGIVER)
        self.pt_user_1 = User.objects.create_user(username='p_user_one', password='pw', role=User.Role.PATIENT)
        self.patient_1 = PatientProfile.objects.create(user=self.pt_user_1, age=72, emergency_contact_name='CG1', emergency_contact_number='1')
        CaregiverPatientRelationship.objects.create(caregiver=self.cg_1, patient=self.patient_1)

        # Caregiver 2
        self.cg_2 = User.objects.create_user(username='caregiver_two', password='Password123!', role=User.Role.CAREGIVER)
        self.pt_user_2 = User.objects.create_user(username='p_user_two', password='pw', role=User.Role.PATIENT)
        self.patient_2 = PatientProfile.objects.create(user=self.pt_user_2, age=80, emergency_contact_name='CG2', emergency_contact_number='2')
        CaregiverPatientRelationship.objects.create(caregiver=self.cg_2, patient=self.patient_2)

        # Existing reminder for patient 1
        self.reminder_1 = Reminder.objects.create(
            patient=self.patient_1,
            title='Patient 1 Medicine',
            category=Reminder.Category.MEDICATION,
            reminder_datetime=timezone.now() + timedelta(hours=2),
            created_by=self.cg_1
        )

    def test_caregiver_view_reminders_list(self):
        self.client.force_login(self.cg_1)
        response = self.client.get(reverse('reminders:caregiver_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Patient 1 Medicine')

    def test_caregiver_create_reminder(self):
        self.client.force_login(self.cg_1)
        dt = (timezone.localtime() + timedelta(days=1)).strftime('%Y-%m-%dT10:00')
        payload = {
            'patient': self.patient_1.id,
            'category': 'MEDICATION',
            'title': 'New Heart Pill',
            'description': 'Take with lunch',
            'reminder_datetime': dt,
            'repeat_pattern': 'DAILY',
            'status': 'PENDING'
        }
        response = self.client.post(reverse('reminders:create'), payload)
        self.assertRedirects(response, reverse('reminders:caregiver_list'))
        self.assertTrue(Reminder.objects.filter(title='New Heart Pill').exists())

    def test_caregiver_edit_reminder(self):
        self.client.force_login(self.cg_1)
        dt = timezone.localtime(self.reminder_1.reminder_datetime).strftime('%Y-%m-%dT%H:%M')
        payload = {
            'patient': self.patient_1.id,
            'category': 'MEDICATION',
            'title': 'Updated Pill Name',
            'description': 'Updated note',
            'reminder_datetime': dt,
            'repeat_pattern': 'ONCE',
            'status': 'DONE'
        }
        response = self.client.post(reverse('reminders:edit', kwargs={'reminder_id': self.reminder_1.id}), payload)
        self.assertRedirects(response, reverse('reminders:caregiver_list'))
        self.reminder_1.refresh_from_db()
        self.assertEqual(self.reminder_1.title, 'Updated Pill Name')
        self.assertEqual(self.reminder_1.status, 'DONE')

    def test_caregiver_delete_reminder(self):
        self.client.force_login(self.cg_1)
        response = self.client.post(reverse('reminders:delete', kwargs={'reminder_id': self.reminder_1.id}))
        self.assertRedirects(response, reverse('reminders:caregiver_list'))
        self.assertFalse(Reminder.objects.filter(id=self.reminder_1.id).exists())

    def test_cross_caregiver_access_prevented(self):
        # Caregiver 2 tries to edit Caregiver 1's reminder
        self.client.force_login(self.cg_2)
        response = self.client.get(reverse('reminders:edit', kwargs={'reminder_id': self.reminder_1.id}))
        self.assertEqual(response.status_code, 404)

        # Caregiver 2 tries to delete Caregiver 1's reminder
        response = self.client.post(reverse('reminders:delete', kwargs={'reminder_id': self.reminder_1.id}))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Reminder.objects.filter(id=self.reminder_1.id).exists())


class PatientMyTodayTests(TestCase):
    """Tests patient "My Today" view, filtering, and completion actions."""

    def setUp(self):
        self.client = Client()
        self.cg = User.objects.create_user(username='cg_main', password='pw', role=User.Role.CAREGIVER)
        self.pt_user = User.objects.create_user(username='pt_main', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.pt_user, age=76, emergency_contact_name='Family', emergency_contact_number='999'
        )
        CaregiverPatientRelationship.objects.create(caregiver=self.cg, patient=self.patient)

        # Create Patient 2 for cross-patient isolation testing
        self.pt_user_2 = User.objects.create_user(username='pt_other', password='pw', role=User.Role.PATIENT)
        self.patient_2 = PatientProfile.objects.create(user=self.pt_user_2, age=82, emergency_contact_name='Other', emergency_contact_number='888')

        # Reminders explicitly scheduled for today's date
        today = timezone.localdate()
        tz = timezone.get_current_timezone()
        from datetime import datetime, time
        
        self.today_med = Reminder.objects.create(
            patient=self.patient,
            category=Reminder.Category.MEDICATION,
            title='Morning Diabetes Pill',
            reminder_datetime=timezone.make_aware(datetime.combine(today, time(8, 0)), tz),
            created_by=self.cg
        )
        self.today_appt = Reminder.objects.create(
            patient=self.patient,
            category=Reminder.Category.APPOINTMENT,
            title='Cardiologist Consultation',
            reminder_datetime=timezone.make_aware(datetime.combine(today, time(14, 0)), tz),
            created_by=self.cg
        )
        self.today_routine = Reminder.objects.create(
            patient=self.patient,
            category=Reminder.Category.ROUTINE,
            title='Evening Assam Tea and Music',
            reminder_datetime=timezone.make_aware(datetime.combine(today, time(18, 0)), tz),
            created_by=self.cg
        )
        # Reminder for next week (should NOT appear in today's main schedule)
        self.future_med = Reminder.objects.create(
            patient=self.patient,
            category=Reminder.Category.MEDICATION,
            title='Next Week Booster',
            reminder_datetime=timezone.make_aware(datetime.combine(today + timedelta(days=7), time(10, 0)), tz),
            created_by=self.cg
        )

    def test_my_today_page_renders_correctly(self):
        self.client.force_login(self.pt_user)
        response = self.client.get(reverse('reminders:today'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Morning Diabetes Pill')
        self.assertContains(response, 'Cardiologist Consultation')
        self.assertContains(response, 'Evening Assam Tea and Music')
        # Future med should not be in today's list
        self.assertNotContains(response, 'Next Week Booster')

    def test_patient_can_complete_reminder(self):
        self.client.force_login(self.pt_user)
        response = self.client.post(reverse('reminders:complete', kwargs={'reminder_id': self.today_med.id}))
        self.assertRedirects(response, reverse('reminders:today'))

        self.today_med.refresh_from_db()
        self.assertEqual(self.today_med.status, Reminder.Status.DONE)
        self.assertIsNotNone(self.today_med.completed_at)

    def test_cross_patient_completion_prevented(self):
        # Patient 2 attempts to mark Patient 1's reminder as done
        self.client.force_login(self.pt_user_2)
        response = self.client.post(reverse('reminders:complete', kwargs={'reminder_id': self.today_med.id}))
        self.assertEqual(response.status_code, 404)
        self.today_med.refresh_from_db()
        self.assertEqual(self.today_med.status, Reminder.Status.PENDING)

    def test_unauthenticated_access_redirects(self):
        response = self.client.get(reverse('reminders:today'))
        self.assertIn(reverse('accounts:login'), response.url)
