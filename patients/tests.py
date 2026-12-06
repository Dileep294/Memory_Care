from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase, Client
from django.urls import reverse
from patients.models import PatientProfile, CaregiverPatientRelationship

User = get_user_model()


class PatientProfileModelTests(TestCase):
    """Tests PatientProfile model creation, one-to-one relationship, and validation."""

    def setUp(self):
        self.patient_user = User.objects.create_user(
            username='elder_hemanta',
            password='SafePass123!',
            first_name='Hemanta',
            last_name='Borah',
            role=User.Role.PATIENT
        )

    def test_patient_profile_creation(self):
        profile = PatientProfile.objects.create(
            user=self.patient_user,
            age=74,
            dementia_stage=PatientProfile.DementiaStage.MIDDLE,
            preferred_language='Assamese',
            interests_and_hobbies='Bihu folk songs, tea garden stories',
            emergency_contact_name='Ananya Borah',
            emergency_contact_number='9876543210',
            address='Jorhat, Assam'
        )
        self.assertEqual(profile.user, self.patient_user)
        self.assertEqual(self.patient_user.patient_profile, profile)
        self.assertEqual(profile.age, 74)
        self.assertEqual(profile.dementia_stage, 'MIDDLE')
        self.assertEqual(profile.full_name, 'Hemanta Borah')
        self.assertIn('Hemanta Borah', str(profile))

    def test_one_to_one_enforcement(self):
        # Create initial profile
        PatientProfile.objects.create(
            user=self.patient_user,
            age=70,
            emergency_contact_name='Contact',
            emergency_contact_number='12345'
        )
        # Attempting to create a second profile for the same user must fail with IntegrityError
        with self.assertRaises(IntegrityError):
            PatientProfile.objects.create(
                user=self.patient_user,
                age=72,
                emergency_contact_name='Contact 2',
                emergency_contact_number='67890'
            )


class CaregiverRelationshipTests(TestCase):
    """Tests linking multiple patients to a caregiver and relationship ownership."""

    def setUp(self):
        self.caregiver = User.objects.create_user(
            username='caregiver_ananya',
            password='Pass123!',
            first_name='Ananya',
            role=User.Role.CAREGIVER
        )
        self.patient_user_1 = User.objects.create_user(username='patient_1', password='pw', role=User.Role.PATIENT)
        self.patient_user_2 = User.objects.create_user(username='patient_2', password='pw', role=User.Role.PATIENT)

        self.profile_1 = PatientProfile.objects.create(
            user=self.patient_user_1, age=72, emergency_contact_name='Ananya', emergency_contact_number='123'
        )
        self.profile_2 = PatientProfile.objects.create(
            user=self.patient_user_2, age=78, emergency_contact_name='Ananya', emergency_contact_number='123'
        )

    def test_one_caregiver_manages_multiple_patients(self):
        CaregiverPatientRelationship.objects.create(
            caregiver=self.caregiver,
            patient=self.profile_1,
            relationship_type='Daughter'
        )
        CaregiverPatientRelationship.objects.create(
            caregiver=self.caregiver,
            patient=self.profile_2,
            relationship_type='Niece'
        )

        managed = self.caregiver.managed_patients.all()
        self.assertEqual(managed.count(), 2)
        self.assertIn(self.profile_1, managed)
        self.assertIn(self.profile_2, managed)


class CaregiverPatientViewTests(TestCase):
    """Tests Caregiver functionality: add, edit, list, detail, and remove relationships."""

    def setUp(self):
        self.client = Client()
        # Caregiver A
        self.caregiver_a = User.objects.create_user(
            username='caregiver_a', password='Password123!', role=User.Role.CAREGIVER
        )
        # Caregiver B
        self.caregiver_b = User.objects.create_user(
            username='caregiver_b', password='Password123!', role=User.Role.CAREGIVER
        )
        # Patient User & Profile for Caregiver A
        self.p_user_a = User.objects.create_user(
            username='patient_a_user', password='pw', first_name='Ramen', last_name='Saikia', role=User.Role.PATIENT
        )
        self.profile_a = PatientProfile.objects.create(
            user=self.p_user_a,
            age=75,
            dementia_stage=PatientProfile.DementiaStage.EARLY,
            emergency_contact_name='Caregiver A',
            emergency_contact_number='9876543210'
        )
        CaregiverPatientRelationship.objects.create(
            caregiver=self.caregiver_a,
            patient=self.profile_a,
            relationship_type='Son'
        )

    def test_caregiver_view_all_linked_patients(self):
        self.client.force_login(self.caregiver_a)
        response = self.client.get(reverse('patients:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ramen Saikia')
        self.assertContains(response, 'Early Stage (Mild)')

    def test_caregiver_view_patient_detail(self):
        self.client.force_login(self.caregiver_a)
        response = self.client.get(reverse('patients:detail', kwargs={'patient_id': self.profile_a.id}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Ramen Saikia')
        self.assertContains(response, '9876543210')

    def test_caregiver_add_patient(self):
        self.client.force_login(self.caregiver_a)
        payload = {
            'first_name': 'Jyoti',
            'last_name': 'Devi',
            'username': 'jyoti_ma',
            'password': 'SafePassJyoti123!',
            'relationship_type': 'Mother',
            'age': 68,
            'dementia_stage': 'MIDDLE',
            'preferred_language': 'Assamese',
            'emergency_contact_name': 'Caregiver A',
            'emergency_contact_number': '9876543210',
            'address': 'Guwahati, Assam',
            'interests_and_hobbies': 'Weaving, Bihu songs',
        }
        response = self.client.post(reverse('patients:create'), payload)
        new_profile = PatientProfile.objects.get(user__username='jyoti_ma')
        self.assertRedirects(response, reverse('patients:detail', kwargs={'patient_id': new_profile.id}))

        # Assert new patient is linked to caregiver A
        self.assertTrue(self.caregiver_a.managed_patients.filter(id=new_profile.id).exists())
        self.assertEqual(new_profile.user.role, User.Role.PATIENT)

    def test_caregiver_edit_patient(self):
        self.client.force_login(self.caregiver_a)
        payload = {
            'first_name': 'Ramen (Updated)',
            'last_name': 'Saikia',
            'age': 76,
            'dementia_stage': 'MIDDLE',
            'preferred_language': 'Bengali',
            'emergency_contact_name': 'New Contact Name',
            'emergency_contact_number': '9998887776',
            'address': 'Silchar, Assam',
            'interests_and_hobbies': 'Updated hobby list',
        }
        response = self.client.post(reverse('patients:edit', kwargs={'patient_id': self.profile_a.id}), payload)
        self.assertRedirects(response, reverse('patients:detail', kwargs={'patient_id': self.profile_a.id}))

        self.profile_a.refresh_from_db()
        self.profile_a.user.refresh_from_db()
        self.assertEqual(self.profile_a.user.first_name, 'Ramen (Updated)')
        self.assertEqual(self.profile_a.age, 76)
        self.assertEqual(self.profile_a.dementia_stage, 'MIDDLE')
        self.assertEqual(self.profile_a.emergency_contact_name, 'New Contact Name')

    def test_caregiver_remove_relationship_safely(self):
        self.client.force_login(self.caregiver_a)
        response = self.client.post(reverse('patients:unlink', kwargs={'patient_id': self.profile_a.id}))
        self.assertRedirects(response, reverse('patients:list'))

        # Relationship removed from caregiver A
        self.assertFalse(self.caregiver_a.managed_patients.filter(id=self.profile_a.id).exists())
        # Patient record and User account are safely preserved!
        self.assertTrue(PatientProfile.objects.filter(id=self.profile_a.id).exists())
        self.assertTrue(User.objects.filter(id=self.p_user_a.id).exists())


class PatientSecurityAndAccessTests(TestCase):
    """Tests security, cross-caregiver data isolation, and invalid ID handling."""

    def setUp(self):
        self.client = Client()
        self.caregiver_a = User.objects.create_user(username='cg_a', password='pw', role=User.Role.CAREGIVER)
        self.caregiver_b = User.objects.create_user(username='cg_b', password='pw', role=User.Role.CAREGIVER)
        self.patient_user = User.objects.create_user(username='pt_user', password='pw', role=User.Role.PATIENT)

        # Patient owned solely by Caregiver A
        self.patient_profile_a = PatientProfile.objects.create(
            user=self.patient_user,
            age=71,
            emergency_contact_name='CG A',
            emergency_contact_number='111222'
        )
        CaregiverPatientRelationship.objects.create(
            caregiver=self.caregiver_a,
            patient=self.patient_profile_a,
            relationship_type='Daughter'
        )

    def test_cross_caregiver_data_leakage_prevented_detail(self):
        # Caregiver B tries to view Caregiver A's patient
        self.client.force_login(self.caregiver_b)
        response = self.client.get(reverse('patients:detail', kwargs={'patient_id': self.patient_profile_a.id}))
        self.assertEqual(response.status_code, 404)

    def test_cross_caregiver_data_leakage_prevented_edit(self):
        # Caregiver B tries to edit Caregiver A's patient
        self.client.force_login(self.caregiver_b)
        response = self.client.post(
            reverse('patients:edit', kwargs={'patient_id': self.patient_profile_a.id}),
            {'first_name': 'Hacked', 'last_name': 'Name', 'age': 80, 'emergency_contact_name': 'X', 'emergency_contact_number': 'Y'}
        )
        self.assertEqual(response.status_code, 404)

    def test_cross_caregiver_data_leakage_prevented_unlink(self):
        # Caregiver B tries to unlink Caregiver A's patient
        self.client.force_login(self.caregiver_b)
        response = self.client.post(reverse('patients:unlink', kwargs={'patient_id': self.patient_profile_a.id}))
        self.assertEqual(response.status_code, 404)

    def test_invalid_patient_ids_return_404(self):
        self.client.force_login(self.caregiver_a)
        invalid_id = 99999
        self.assertEqual(self.client.get(reverse('patients:detail', kwargs={'patient_id': invalid_id})).status_code, 404)
        self.assertEqual(self.client.get(reverse('patients:edit', kwargs={'patient_id': invalid_id})).status_code, 404)
        self.assertEqual(self.client.post(reverse('patients:unlink', kwargs={'patient_id': invalid_id})).status_code, 404)

    def test_unauthenticated_user_blocked(self):
        # Anonymous user redirected to login
        response = self.client.get(reverse('patients:list'))
        self.assertIn(reverse('accounts:login'), response.url)
        response = self.client.get(reverse('patients:detail', kwargs={'patient_id': self.patient_profile_a.id}))
        self.assertIn(reverse('accounts:login'), response.url)

    def test_patient_user_blocked_from_caregiver_module(self):
        # Patient trying to access caregiver patient management
        self.client.force_login(self.patient_user)
        response = self.client.get(reverse('patients:list'), follow=True)
        # Should be redirected to patient dashboard with a permission message
        self.assertRedirects(response, reverse('accounts:patient_dashboard'))
        self.assertContains(response, 'You do not have permission')
