from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.test import TestCase, Client
from django.urls import reverse

User = get_user_model()


class CustomUserModelTests(TestCase):
    """Tests custom User model creation, role choices, and properties."""

    def test_create_regular_user_default_role(self):
        user = User.objects.create_user(
            username='elder_gogoi',
            password='SafePassword123!',
            first_name='Bhaben',
            last_name='Gogoi',
            phone_number='9876543210',
            emergency_contact_name='Anamika Gogoi',
            emergency_contact_phone='9876543211',
            preferred_language='Assamese'
        )
        self.assertEqual(user.username, 'elder_gogoi')
        self.assertEqual(user.role, User.Role.PATIENT)
        self.assertTrue(user.is_patient)
        self.assertFalse(user.is_caregiver)
        self.assertFalse(user.is_doctor)
        self.assertFalse(user.is_admin_role)
        self.assertEqual(user.phone_number, '9876543210')
        self.assertEqual(str(user), 'Bhaben Gogoi (Patient)')

    def test_create_superuser_assigns_admin_role(self):
        admin_user = User.objects.create_superuser(
            username='admin_user',
            password='AdminPassword123!',
            email='admin@memorycare.org'
        )
        self.assertTrue(admin_user.is_superuser)
        self.assertTrue(admin_user.is_staff)
        self.assertEqual(admin_user.role, User.Role.ADMIN)
        self.assertTrue(admin_user.is_admin_role)

    def test_all_four_roles(self):
        patient = User.objects.create_user(username='u_patient', password='pw', role=User.Role.PATIENT)
        caregiver = User.objects.create_user(username='u_caregiver', password='pw', role=User.Role.CAREGIVER)
        doctor = User.objects.create_user(username='u_doctor', password='pw', role=User.Role.DOCTOR)
        admin = User.objects.create_user(username='u_admin', password='pw', role=User.Role.ADMIN)

        self.assertTrue(patient.is_patient)
        self.assertTrue(caregiver.is_caregiver)
        self.assertTrue(doctor.is_doctor)
        self.assertTrue(admin.is_admin_role)


class RegistrationTests(TestCase):
    """Tests registration workflows for Patient and Caregiver."""

    def setUp(self):
        self.client = Client()

    def test_patient_registration_success(self):
        payload = {
            'username': 'nagen_barua',
            'first_name': 'Nagen',
            'last_name': 'Barua',
            'password': 'SecurePatientPass123!',
            'confirm_password': 'SecurePatientPass123!',
            'emergency_contact_name': 'Ruprekha Barua',
            'emergency_contact_phone': '9876543210',
            'preferred_language': 'Assamese'
        }
        response = self.client.post(reverse('accounts:register_patient'), payload)
        self.assertRedirects(response, reverse('accounts:patient_dashboard'))

        user = User.objects.get(username='nagen_barua')
        self.assertEqual(user.role, User.Role.PATIENT)
        self.assertTrue(check_password('SecurePatientPass123!', user.password))
        self.assertEqual(user.preferred_language, 'Assamese')

    def test_patient_registration_password_mismatch(self):
        payload = {
            'username': 'mismatch_patient',
            'password': 'FirstPassword123!',
            'confirm_password': 'SecondPasswordDifferent!',
        }
        response = self.client.post(reverse('accounts:register_patient'), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Passwords do not match')
        self.assertFalse(User.objects.filter(username='mismatch_patient').exists())

    def test_patient_registration_duplicate_username(self):
        User.objects.create_user(username='existing_user', password='password123')
        payload = {
            'username': 'existing_user',
            'password': 'NewPassword123!',
            'confirm_password': 'NewPassword123!',
        }
        response = self.client.post(reverse('accounts:register_patient'), payload)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A user with that username already exists')

    def test_caregiver_registration_success(self):
        payload = {
            'username': 'caregiver_priya',
            'first_name': 'Priya',
            'last_name': 'Sharma',
            'email': 'priya@example.com',
            'phone_number': '9123456789',
            'relationship_to_patient': 'Daughter',
            'password': 'CaregiverSecretPass123!',
            'confirm_password': 'CaregiverSecretPass123!',
        }
        response = self.client.post(reverse('accounts:register_caregiver'), payload)
        self.assertRedirects(response, reverse('accounts:caregiver_dashboard'))

        user = User.objects.get(username='caregiver_priya')
        self.assertEqual(user.role, User.Role.CAREGIVER)
        self.assertEqual(user.relationship_to_patient, 'Daughter')
        self.assertTrue(check_password('CaregiverSecretPass123!', user.password))


class AuthenticationTests(TestCase):
    """Tests Login, Logout, and Password Hashing."""

    def setUp(self):
        self.client = Client()
        self.password = 'UserSecretPass123!'
        self.user = User.objects.create_user(
            username='test_login_user',
            password=self.password,
            role=User.Role.PATIENT
        )

    def test_password_hashing(self):
        # Assert password is NOT stored as plain text
        self.assertNotEqual(self.user.password, self.password)
        self.assertTrue(self.user.password.startswith('pbkdf2_sha256$'))
        self.assertTrue(self.user.check_password(self.password))

    def test_login_valid_credentials(self):
        response = self.client.post(reverse('accounts:login'), {
            'username': 'test_login_user',
            'password': self.password
        })
        # Successful login redirects to dashboard_redirect dispatcher (302)
        self.assertRedirects(response, reverse('accounts:dashboard_redirect'), target_status_code=302)
        # Following redirect leads to patient dashboard
        redirect_response = self.client.get(reverse('accounts:dashboard_redirect'))
        self.assertRedirects(redirect_response, reverse('accounts:patient_dashboard'))

    def test_login_invalid_credentials(self):
        response = self.client.post(reverse('accounts:login'), {
            'username': 'test_login_user',
            'password': 'WrongPassword999!'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Incorrect username or password')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_functionality(self):
        self.client.login(username='test_login_user', password=self.password)
        self.assertIn('_auth_user_id', self.client.session)

        response = self.client.get(reverse('accounts:logout'))
        self.assertRedirects(response, reverse('core:home'))
        self.assertNotIn('_auth_user_id', self.client.session)


class RoleBasedAccessAndRedirectTests(TestCase):
    """Tests role-based redirects and access control."""

    def setUp(self):
        self.client = Client()
        self.patient = User.objects.create_user(username='p_user', password='pw', role=User.Role.PATIENT)
        self.caregiver = User.objects.create_user(username='c_user', password='pw', role=User.Role.CAREGIVER)
        self.doctor = User.objects.create_user(username='d_user', password='pw', role=User.Role.DOCTOR)
        self.admin = User.objects.create_user(username='a_user', password='pw', role=User.Role.ADMIN, is_staff=True)

    def test_role_based_redirects(self):
        # 1. Patient redirect
        self.client.force_login(self.patient)
        response = self.client.get(reverse('accounts:dashboard_redirect'))
        self.assertRedirects(response, reverse('accounts:patient_dashboard'))

        # 2. Caregiver redirect
        self.client.force_login(self.caregiver)
        response = self.client.get(reverse('accounts:dashboard_redirect'))
        self.assertRedirects(response, reverse('accounts:caregiver_dashboard'))

        # 3. Doctor redirect
        self.client.force_login(self.doctor)
        response = self.client.get(reverse('accounts:dashboard_redirect'))
        self.assertRedirects(response, reverse('accounts:doctor_dashboard'))

        # 4. Admin redirect
        self.client.force_login(self.admin)
        response = self.client.get(reverse('accounts:dashboard_redirect'))
        self.assertRedirects(response, '/admin/')

    def test_unauthenticated_access_denied(self):
        for url_name in ['accounts:patient_dashboard', 'accounts:caregiver_dashboard', 'accounts:doctor_dashboard']:
            response = self.client.get(reverse(url_name))
            login_url = reverse('accounts:login')
            self.assertIn(login_url, response.url)

    def test_unauthorized_role_access_redirects_with_message(self):
        # Patient attempting to access Doctor dashboard
        self.client.force_login(self.patient)
        response = self.client.get(reverse('accounts:doctor_dashboard'), follow=True)
        # Should be redirected to their own dashboard
        self.assertRedirects(response, reverse('accounts:patient_dashboard'))
        self.assertContains(response, 'You do not have permission')

        # Caregiver attempting to access Doctor dashboard
        self.client.force_login(self.caregiver)
        response = self.client.get(reverse('accounts:doctor_dashboard'), follow=True)
        self.assertRedirects(response, reverse('accounts:caregiver_dashboard'))
        self.assertContains(response, 'You do not have permission')

    def test_admin_can_access_all_dashboards(self):
        self.client.force_login(self.admin)
        for url_name in ['accounts:patient_dashboard', 'accounts:caregiver_dashboard', 'accounts:doctor_dashboard']:
            response = self.client.get(reverse(url_name))
            self.assertEqual(response.status_code, 200)
