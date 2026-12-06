from django.test import TestCase, Client
from django.urls import reverse


class CoreAppTests(TestCase):
    """Smoke tests for MemoryCare landing page and accessibility markers."""

    def setUp(self):
        self.client = Client()

    def test_home_page_status_and_template(self):
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'core/index.html')
        self.assertTemplateUsed(response, 'base.html')

    def test_accessibility_markers_in_base_template(self):
        response = self.client.get(reverse('core:home'))
        # Check for skip-to-content landmark
        self.assertContains(response, 'Skip to main content')
        # Check for font size controls
        self.assertContains(response, 'font-size-btn')
        # Check for contrast toggle
        self.assertContains(response, 'toggle-contrast-btn')
        # Check for Elderline helpline
        self.assertContains(response, '14567')
