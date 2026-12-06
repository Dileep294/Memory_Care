import json
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, Client
from django.urls import reverse

from patients.models import PatientProfile, CaregiverPatientRelationship
from games.models import Game, GameSession
from reminders.models import Reminder
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


class VoiceAssistanceModelAndApiTests(TestCase):
    """
    Tests for PatientProfile voice assistance fields and the voice settings API.
    """

    def setUp(self):
        self.client = Client()

        # Create Patient User & Profile
        self.patient_user = User.objects.create_user(
            username='borah_dadu',
            email='borah@example.com',
            password='SafePassword123!',
            first_name='Hemanta',
            last_name='Borah',
            role='PATIENT'
        )
        self.patient_profile = PatientProfile.objects.create(
            user=self.patient_user,
            age=72,
            dementia_stage=PatientProfile.DementiaStage.EARLY,
            emergency_contact_name='Rumi Borah',
            emergency_contact_number='+91 9876543210'
        )

        # Create Caregiver User
        self.caregiver_user = User.objects.create_user(
            username='rumi_caregiver',
            email='rumi@example.com',
            password='SafePassword123!',
            first_name='Rumi',
            last_name='Borah',
            role='CAREGIVER'
        )
        CaregiverPatientRelationship.objects.create(
            caregiver=self.caregiver_user,
            patient=self.patient_profile,
            relationship_type='Daughter',
            is_primary=True
        )

        # Create Unrelated Caregiver
        self.other_caregiver = User.objects.create_user(
            username='stranger_caregiver',
            email='stranger@example.com',
            password='SafePassword123!',
            role='CAREGIVER'
        )

    def test_patient_profile_voice_defaults(self):
        """Voice assistance should default to enabled, calm 0.9 speed, and English."""
        self.assertTrue(self.patient_profile.voice_assistance_enabled)
        self.assertEqual(self.patient_profile.voice_speed, 0.9)
        self.assertEqual(self.patient_profile.voice_language, 'en')

    def test_patient_profile_update_voice_preferences(self):
        """Caregivers or patients can update voice preferences to Assamese or Hindi."""
        self.patient_profile.voice_assistance_enabled = False
        self.patient_profile.voice_speed = 0.8
        self.patient_profile.voice_language = 'as'
        self.patient_profile.save()

        self.patient_profile.refresh_from_db()
        self.assertFalse(self.patient_profile.voice_assistance_enabled)
        self.assertEqual(self.patient_profile.voice_speed, 0.8)
        self.assertEqual(self.patient_profile.voice_language, 'as')

    def test_voice_speed_validators(self):
        """Voice speed must be bounded within 0.5 and 1.5."""
        self.patient_profile.voice_speed = 2.0
        with self.assertRaises(ValidationError):
            self.patient_profile.full_clean()

        self.patient_profile.voice_speed = 0.3
        with self.assertRaises(ValidationError):
            self.patient_profile.full_clean()

    def test_api_get_voice_settings_patient(self):
        """Authenticated patient gets their current voice settings."""
        self.client.force_login(self.patient_user)
        url = reverse('patients:api_voice_settings')
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertTrue(data['voice_assistance_enabled'])
        self.assertEqual(data['voice_speed'], 0.9)
        self.assertEqual(data['voice_language'], 'en')

    def test_api_post_voice_settings_patient(self):
        """Patient updates their own voice assistance preferences."""
        self.client.force_login(self.patient_user)
        url = reverse('patients:api_voice_settings')
        payload = {
            'enabled': False,
            'speed': 0.85,
            'language': 'as'
        }
        response = self.client.post(url, data=json.dumps(payload), content_type='application/json')

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertFalse(data['voice_assistance_enabled'])
        self.assertEqual(data['voice_speed'], 0.85)
        self.assertEqual(data['voice_language'], 'as')

        self.patient_profile.refresh_from_db()
        self.assertFalse(self.patient_profile.voice_assistance_enabled)
        self.assertEqual(self.patient_profile.voice_speed, 0.85)
        self.assertEqual(self.patient_profile.voice_language, 'as')

    def test_api_caregiver_updates_patient_settings(self):
        """Caregiver can update settings for their linked patient using patient_id."""
        self.client.force_login(self.caregiver_user)
        url = reverse('patients:api_voice_settings')
        payload = {
            'patient_id': self.patient_profile.id,
            'enabled': True,
            'speed': 1.0,
            'language': 'hi'
        }
        response = self.client.post(url, data=json.dumps(payload), content_type='application/json')

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data['success'])
        self.assertTrue(data['voice_assistance_enabled'])
        self.assertEqual(data['voice_language'], 'hi')

        self.patient_profile.refresh_from_db()
        self.assertEqual(self.patient_profile.voice_language, 'hi')
        self.assertEqual(self.patient_profile.voice_speed, 1.0)

    def test_api_unauthorized_caregiver_cannot_update_other_patient(self):
        """Unlinked caregiver cannot modify another patient's voice settings."""
        self.client.force_login(self.other_caregiver)
        url = reverse('patients:api_voice_settings')
        payload = {
            'patient_id': self.patient_profile.id,
            'enabled': False
        }
        response = self.client.post(url, data=json.dumps(payload), content_type='application/json')
        self.assertEqual(response.status_code, 404)

    def test_api_invalid_speed_rejected(self):
        """Voice speed below 0.5 or above 1.5 is rejected with 400 error."""
        self.client.force_login(self.patient_user)
        url = reverse('patients:api_voice_settings')
        payload = {'speed': 2.5}
        response = self.client.post(url, data=json.dumps(payload), content_type='application/json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('Voice speed must be between', response.json()['error'])

    def test_api_invalid_language_rejected(self):
        """Unsupported language code is rejected with 400 error."""
        self.client.force_login(self.patient_user)
        url = reverse('patients:api_voice_settings')
        payload = {'language': 'fr'}
        response = self.client.post(url, data=json.dumps(payload), content_type='application/json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('Invalid language code', response.json()['error'])

    def test_api_anonymous_user_session_fallback(self):
        """Anonymous guest user can toggle voice settings stored in session."""
        url = reverse('patients:api_voice_settings')
        payload = {'enabled': False, 'speed': 0.8, 'language': 'as'}
        response = self.client.post(url, data=json.dumps(payload), content_type='application/json')

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data['voice_assistance_enabled'])
        self.assertEqual(data['voice_language'], 'as')

        # GET retrieves session preferences
        get_res = self.client.get(url)
        self.assertEqual(get_res.status_code, 200)
        self.assertFalse(get_res.json()['voice_assistance_enabled'])


class VoiceAssistanceTemplateIntegrationTests(TestCase):
    """
    Tests verifying that Voice Assistance controls and spoken buttons render correctly in UI.
    """

    def setUp(self):
        self.client = Client()
        self.patient_user = User.objects.create_user(
            username='test_patient',
            password='Password123!',
            first_name='Anjali',
            role='PATIENT'
        )
        self.patient_profile = PatientProfile.objects.create(
            user=self.patient_user,
            age=68,
            voice_assistance_enabled=True,
            voice_speed=0.9,
            voice_language='en',
            emergency_contact_name='Son',
            emergency_contact_number='1234567890'
        )
        self.game = Game.objects.create(
            title='Assam Cultural Match',
            slug='memory-match-test',
            category='MEMORY',
            difficulty_level='EASY',
            instructions='Flip cards to match cultural symbols.',
            is_active=True
        )

    def test_base_template_accessibility_bar_has_voice_controls(self):
        """Base template should contain voice toggle, language select, speed, and playback controls."""
        self.client.force_login(self.patient_user)
        response = self.client.get(reverse('accounts:patient_dashboard'))

        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        # Voice toggle button
        self.assertIn('id="voice-toggle-btn"', content)
        self.assertIn('🔊 Voice: ON', content)

        # Language dropdown options
        self.assertIn('id="voice-lang-select"', content)
        self.assertIn('English', content)
        self.assertIn('অসমীয়া (Assamese)', content)
        self.assertIn('हिन्दी (Hindi)', content)

        # Speed control
        self.assertIn('id="voice-speed-select"', content)
        self.assertIn('0.8x (Gentle)', content)
        self.assertIn('0.9x (Calm)', content)

        # Playback pill
        self.assertIn('id="voice-playback-pill"', content)
        self.assertIn('id="voice-playpause-btn"', content)
        self.assertIn('id="voice-stop-btn"', content)

        # Script inclusion
        self.assertIn('js/voice_assistant.js', content)

        # Patient preferences in config tag
        self.assertIn('data-voice-enabled="true"', content)
        self.assertIn('data-voice-lang="en"', content)

    def test_patient_assamese_profile_renders_translated_voice_buttons(self):
        """When patient has voice_language='as', interface displays Assamese voice buttons."""
        self.patient_profile.voice_language = 'as'
        self.patient_profile.save()
        self.client.force_login(self.patient_user)

        res = self.client.get(reverse('games:instructions', kwargs={'slug': self.game.slug}))
        self.assertEqual(res.status_code, 200)
        content = res.content.decode('utf-8')
        self.assertIn('id="speak-instructions-btn"', content)
        self.assertIn('🔊 নিৰ্দেশনা শুনক', content)

    def test_game_instructions_has_listen_button(self):
        """Game instructions template renders spoken instructions button with multilingual data."""
        self.client.force_login(self.patient_user)
        response = self.client.get(reverse('games:instructions', kwargs={'slug': self.game.slug}))

        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        self.assertIn('id="speak-instructions-btn"', content)
        self.assertIn('🔊 Listen to Instructions', content)
        self.assertIn('data-voice-speak=', content)
        self.assertIn('data-voice-as=', content)
        self.assertIn('data-voice-hi=', content)

    def test_my_today_reminders_has_schedule_and_medication_voice_buttons(self):
        """My Today page provides spoken announcements for daily routine and medicines."""
        self.client.force_login(self.patient_user)
        
        # Create a scheduled medication
        Reminder.objects.create(
            patient=self.patient_profile,
            created_by=self.patient_user,
            title='Morning Blood Pressure Pill',
            category=Reminder.Category.MEDICATION,
            reminder_datetime=timezone.now() + timedelta(hours=1),
            description='Take with half a glass of warm water'
        )

        response = self.client.get(reverse('reminders:today'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        # Top schedule announcement button
        self.assertIn('id="announce-schedule-btn"', content)
        self.assertIn("🔊 Announce Today's Schedule", content)

        # Individual medication listen button
        self.assertIn('🔊 Listen', content)
        self.assertIn('Morning Blood Pressure Pill', content)

    def test_game_session_summary_has_spoken_feedback_button(self):
        """Game summary page has spoken feedback button celebrating patient achievement."""
        self.client.force_login(self.patient_user)
        session = GameSession.objects.create(
            patient=self.patient_profile,
            game=self.game,
            score=95,
            max_score=100,
            time_taken_seconds=45,
            mistakes_count=1,
            difficulty_level='EASY',
            completion_status=GameSession.CompletionStatus.COMPLETED
        )

        response = self.client.get(reverse('games:session_summary', kwargs={'session_id': session.id}))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        self.assertIn('id="speak-summary-btn"', content)
        self.assertIn('🔊 Hear Summary', content)
        self.assertIn('Wonderful job!', content)

    def test_patient_dashboard_has_spoken_greeting(self):
        """Patient dashboard includes spoken greeting button."""
        self.client.force_login(self.patient_user)
        response = self.client.get(reverse('accounts:patient_dashboard'))

        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        self.assertIn('id="listen-greeting-btn"', content)
        self.assertIn('🔊 Listen to Greeting', content)
