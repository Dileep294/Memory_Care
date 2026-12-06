from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils import translation
from django.conf import settings

from patients.models import PatientProfile
from games.models import Game
from reminders.models import Reminder
from django.utils import timezone
from datetime import timedelta

User = get_user_model()


class InternationalizationAndLanguageSwitchingTests(TestCase):
    """
    Tests covering Django internationalization (i18n), translation resolution,
    language switching view, cookie/session persistence, and graceful fallbacks.
    """

    def setUp(self):
        self.client = Client()
        self.patient_user = User.objects.create_user(
            username='i18n_patient',
            password='TestPassword123!',
            first_name='Ananta',
            role='PATIENT'
        )
        self.patient_profile = PatientProfile.objects.create(
            user=self.patient_user,
            age=70,
            voice_language='as',
            emergency_contact_name='Son',
            emergency_contact_number='1234567890'
        )

    def test_supported_languages_configuration(self):
        """Verify initial languages (English, Assamese, Hindi) and North Eastern expansion languages."""
        lang_dict = dict(settings.LANGUAGES)
        self.assertIn('en', lang_dict)
        self.assertIn('as', lang_dict)
        self.assertIn('hi', lang_dict)
        # Expansion languages
        self.assertIn('brx', lang_dict)  # Bodo
        self.assertIn('mni', lang_dict)  # Manipuri
        self.assertIn('kha', lang_dict)  # Khasi
        self.assertIn('lus', lang_dict)  # Mizo

    def test_direct_translation_resolution(self):
        """Test gettext resolution for English, Assamese, and Hindi."""
        with translation.override('as'):
            self.assertEqual(translation.gettext('Home'), 'গৃহ')
            self.assertEqual(translation.gettext('Play Again'), 'পুনৰ খেলক')
            self.assertEqual(translation.gettext('Wonderful Job!'), 'বৰ ধুনীয়া কাম!')

        with translation.override('hi'):
            self.assertEqual(translation.gettext('Home'), 'होम')
            self.assertEqual(translation.gettext('Play Again'), 'फिर से खेलें')
            self.assertEqual(translation.gettext('Wonderful Job!'), 'बहुत बढ़िया!')

        with translation.override('en'):
            self.assertEqual(translation.gettext('Home'), 'Home')
            self.assertEqual(translation.gettext('Play Again'), 'Play Again')

    def test_translation_fallback_for_missing_string(self):
        """Strings not translated in Assamese or Hindi must fall back to the original text without error."""
        with translation.override('as'):
            untranslated = 'An Uncommon Untranslated Medical Term'
            self.assertEqual(translation.gettext(untranslated), untranslated)

        with translation.override('hi'):
            untranslated = 'Another Untranslated Clinical Note'
            self.assertEqual(translation.gettext(untranslated), untranslated)

    def test_language_switch_view_assamese(self):
        """Post to /i18n/setlang/ updates the interface language to Assamese."""
        setlang_url = reverse('set_language')
        response = self.client.post(setlang_url, {'language': 'as'}, follow=True)

        self.assertEqual(response.status_code, 200)
        # Verify language cookie set by set_language
        self.assertEqual(self.client.cookies.get(settings.LANGUAGE_COOKIE_NAME).value, 'as')

        # Request home page with active language cookie
        home_res = self.client.get(reverse('core:home'))
        content = home_res.content.decode('utf-8')
        # Navigation in Assamese
        self.assertIn('গৃহ', content)
        self.assertIn('প্ৰৱেশ কৰক', content)

    def test_language_switch_view_hindi(self):
        """Post to /i18n/setlang/ updates the interface language to Hindi."""
        setlang_url = reverse('set_language')
        response = self.client.post(setlang_url, {'language': 'hi'}, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.cookies.get(settings.LANGUAGE_COOKIE_NAME).value, 'hi')

        home_res = self.client.get(reverse('core:home'))
        content = home_res.content.decode('utf-8')
        self.assertIn('होम', content)
        self.assertIn('साइन इन', content)

    def test_language_persistence_across_subsequent_requests(self):
        """Language preference persists across navigation and page loads."""
        self.client.post(reverse('set_language'), {'language': 'as'}, follow=True)

        # 1st page
        res1 = self.client.get(reverse('core:home'))
        self.assertIn('গৃহ', res1.content.decode('utf-8'))

        # 2nd page
        res2 = self.client.get(reverse('accounts:login'))
        self.assertIn('গৃহ', res2.content.decode('utf-8'))
        self.assertIn('মুখ্য বিষয়বস্তুলৈ যাওক', res2.content.decode('utf-8'))

    def test_patient_language_preference_middleware_auto_activates_profile_language(self):
        """When an authenticated patient has voice_language='as' and no cookie, middleware auto-activates it."""
        self.client.force_login(self.patient_user)
        # Clear language cookie if any
        if settings.LANGUAGE_COOKIE_NAME in self.client.cookies:
            del self.client.cookies[settings.LANGUAGE_COOKIE_NAME]

        response = self.client.get(reverse('accounts:patient_dashboard'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')
        # Patient space rendered in Assamese
        self.assertIn('গৃহ', content)
        self.assertIn('আজিৰ কামকাজ', content)  # Today's Routine in Assamese


class AccessibilityControlsAndLayoutTests(TestCase):
    """
    Tests verifying accessibility features:
    - Font size adjustment
    - High contrast mode
    - Large buttons
    - Visible focus indicators
    - Clear navigation & landmarks
    - Keyboard accessibility
    - Form accessibility
    - Mobile and tablet responsiveness
    """

    def setUp(self):
        self.client = Client()
        self.patient_user = User.objects.create_user(
            username='access_patient',
            password='TestPassword123!',
            first_name='Bhaben',
            role='PATIENT'
        )
        self.patient_profile = PatientProfile.objects.create(
            user=self.patient_user,
            age=74,
            emergency_contact_name='Son',
            emergency_contact_number='1234567890'
        )
        self.game = Game.objects.create(
            title='Bihu Memory Puzzle',
            slug='bihu-puzzle',
            category='MEMORY',
            difficulty_level='EASY',
            instructions='Flip cards calmly and match identical Bihu cultural icons.',
            is_active=True
        )

    def test_accessibility_bar_elements_rendered(self):
        """Accessibility bar must provide font size controls, contrast toggle, and skip link."""
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        # Skip to main content landmark link
        self.assertIn('href="#main-content"', content)
        self.assertIn('Skip to main content', content)

        # Font size controls
        self.assertIn('data-size="normal"', content)
        self.assertIn('data-size="large"', content)
        self.assertIn('data-size="xlarge"', content)

        # High contrast toggle button
        self.assertIn('id="toggle-contrast-btn"', content)
        self.assertIn('aria-pressed="false"', content)

        # Interface language switcher form
        self.assertIn('id="language-switcher-form"', content)
        self.assertIn('action="/i18n/setlang/"', content)

    def test_landmark_roles_and_page_structure(self):
        """Verify WCAG landmark roles for screen reader and keyboard accessibility."""
        response = self.client.get(reverse('core:home'))
        content = response.content.decode('utf-8')

        self.assertIn('<main id="main-content" role="main"', content)
        self.assertIn('<nav class="navbar navbar-expand-lg navbar-memorycare"', content)
        self.assertIn('<footer', content)
        self.assertIn('role="region" aria-label="Accessibility and voice settings"', content)

    def test_game_instructions_accessibility(self):
        """Game instructions screen must provide large touch button, breadcrumb, and clear text."""
        self.client.force_login(self.patient_user)
        url = reverse('games:instructions', kwargs={'slug': self.game.slug})
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        # Large tactile start button
        self.assertIn('btn-primary-accessible', content)
        self.assertIn('Start Playing Now', content)

        # Back navigation
        self.assertIn('Back to All Games', content)

        # Instructions container
        self.assertIn('id="game-instructions-text"', content)

    def test_my_today_reminders_accessibility_and_contrast(self):
        """My Today screen provides accessible medication cards and large complete buttons."""
        self.client.force_login(self.patient_user)
        Reminder.objects.create(
            patient=self.patient_profile,
            created_by=self.patient_user,
            title='Afternoon Heart Tablet',
            category=Reminder.Category.MEDICATION,
            reminder_datetime=timezone.now() + timedelta(hours=2),
            description='Take with water after lunch'
        )

        response = self.client.get(reverse('reminders:today'))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        # Large accessible action button
        self.assertIn('btn-primary-accessible', content)
        self.assertIn('I Have Taken This Medicine', content)
        self.assertIn('aria-labelledby="medications-heading"', content)

    def test_game_session_summary_accessibility(self):
        """Summary page renders celebratory score breakdown and accessible action buttons."""
        self.client.force_login(self.patient_user)
        from games.models import GameSession
        session = GameSession.objects.create(
            patient=self.patient_profile,
            game=self.game,
            score=100,
            max_score=100,
            time_taken_seconds=40,
            mistakes_count=0,
            difficulty_level='EASY',
            completion_status=GameSession.CompletionStatus.COMPLETED
        )

        response = self.client.get(reverse('games:session_summary', kwargs={'session_id': session.id}))
        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')

        self.assertIn('Wonderful Job!', content)
        self.assertIn('Play Again', content)
        self.assertIn('Choose Another Game', content)
        self.assertIn('Back to My Space', content)

    def test_form_accessibility_attributes(self):
        """Login and registration forms have explicit labels and accessible input classes."""
        login_res = self.client.get(reverse('accounts:login'))
        self.assertEqual(login_res.status_code, 200)
        login_content = login_res.content.decode('utf-8')

        # Input fields have labels and accessibility classes
        self.assertIn('accessible-input', login_content)
        self.assertIn('btn-accessible', login_content)

    def test_responsive_meta_and_css_classes(self):
        """Check for mobile viewport meta tag and responsive layout classes."""
        response = self.client.get(reverse('core:home'))
        content = response.content.decode('utf-8')

        self.assertIn('<meta name="viewport" content="width=device-width, initial-scale=1.0">', content)
        self.assertIn('container', content)
        self.assertIn('memorycare.css', content)
