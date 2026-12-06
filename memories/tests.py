import io
import os
import shutil
import tempfile
from PIL import Image
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from patients.models import PatientProfile, CaregiverPatientRelationship
from memories.models import FamiliarPerson, LifeMemory
from memories.validators import validate_image_file, validate_audio_file

User = get_user_model()
TEMP_MEDIA_ROOT = tempfile.mkdtemp()


def create_dummy_image(name='test.jpg'):
    """Helper to generate a valid in-memory dummy image file."""
    image_io = io.BytesIO()
    image = Image.new('RGB', (100, 100), color='green')
    image.save(image_io, format='JPEG')
    image_io.seek(0)
    return SimpleUploadedFile(name, image_io.read(), content_type='image/jpeg')


def create_dummy_audio(name='voice.mp3'):
    """Helper to generate a valid dummy audio file."""
    return SimpleUploadedFile(name, b'ID3dummy_audio_bytes_content_here', content_type='audio/mpeg')


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class MemoriesMediaValidationTests(TestCase):
    """Tests file type, size, and integrity validation for images and voice notes."""

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        if os.path.exists(TEMP_MEDIA_ROOT):
            shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)

    def test_valid_image_passes(self):
        valid_img = create_dummy_image('valid.png')
        # Should not raise exception
        validate_image_file(valid_img)

    def test_invalid_image_extension_rejected(self):
        invalid_file = SimpleUploadedFile('malicious.exe', b'fake binary', content_type='application/octet-stream')
        with self.assertRaises(ValidationError) as ctx:
            validate_image_file(invalid_file)
        self.assertIn('Unsupported image format', str(ctx.exception))

    def test_corrupted_image_rejected(self):
        corrupt_img = SimpleUploadedFile('corrupt.jpg', b'not a real image payload', content_type='image/jpeg')
        with self.assertRaises(ValidationError) as ctx:
            validate_image_file(corrupt_img)
        self.assertIn('not a valid or readable image', str(ctx.exception))

    def test_valid_audio_passes(self):
        valid_audio = create_dummy_audio('greeting.mp3')
        validate_audio_file(valid_audio)

    def test_invalid_audio_extension_rejected(self):
        invalid_audio = SimpleUploadedFile('script.sh', b'echo hello', content_type='text/plain')
        with self.assertRaises(ValidationError) as ctx:
            validate_audio_file(invalid_audio)
        self.assertIn('Unsupported audio format', str(ctx.exception))


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class MemoriesModelAndCRUDTests(TestCase):
    """Tests model creation, cultural festival categories, editing, and deletion."""

    def setUp(self):
        self.client = Client()
        self.caregiver = User.objects.create_user(username='cg_assam', password='Pass123!', role=User.Role.CAREGIVER)
        self.patient_user = User.objects.create_user(username='pt_gogoi', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.patient_user, age=77, emergency_contact_name='Daughter', emergency_contact_number='123'
        )
        CaregiverPatientRelationship.objects.create(caregiver=self.caregiver, patient=self.patient)

    def test_create_familiar_person_with_media(self):
        photo = create_dummy_image('daughter.jpg')
        voice = create_dummy_audio('daughter_greeting.mp3')
        person = FamiliarPerson.objects.create(
            patient=self.patient,
            name='Ananya (Bonty)',
            relationship='Daughter',
            photograph=photo,
            short_description='Your eldest daughter who lives in Guwahati. Visits on Sundays.',
            voice_note=voice,
            created_by=self.caregiver
        )
        self.assertEqual(person.name, 'Ananya (Bonty)')
        self.assertEqual(person.relationship, 'Daughter')
        self.assertTrue(person.photograph.url.startswith('/media/memories/'))
        self.assertTrue(person.voice_note.url.startswith('/media/memories/'))
        self.assertIn('Ananya (Bonty)', str(person))

    def test_create_life_memory_cultural_festival(self):
        photo = create_dummy_image('bihu.jpg')
        memory = LifeMemory.objects.create(
            patient=self.patient,
            title='Rongali Bihu in Jorhat Ancestral Courtyard',
            category=LifeMemory.Category.CULTURAL_FESTIVAL,
            festival_name='Rongali Bihu',
            description='Dancing with the dhol and pepa under the old mango tree.',
            photograph=photo,
            created_by=self.caregiver
        )
        self.assertEqual(memory.festival_name, 'Rongali Bihu')
        self.assertEqual(memory.category, 'CULTURAL_FESTIVAL')
        self.assertIn('Rongali Bihu', str(memory))

    def test_life_memory_without_optional_media(self):
        # Missing photo and audio must work gracefully
        memory = LifeMemory.objects.create(
            patient=self.patient,
            title='First Day at Cotton College',
            category=LifeMemory.Category.CHILDHOOD_YOUTH,
            description='Walking down the Panbazar street with grandfather.',
            created_by=self.caregiver
        )
        self.assertFalse(bool(memory.photograph))
        self.assertFalse(bool(memory.voice_recording))
        self.assertEqual(memory.title, 'First Day at Cotton College')

    def test_caregiver_edit_person(self):
        self.client.force_login(self.caregiver)
        person = FamiliarPerson.objects.create(
            patient=self.patient,
            name='Rahul',
            relationship='Grandchild',
            photograph=create_dummy_image('rahul.jpg'),
            short_description='Grandson playing cricket',
            created_by=self.caregiver
        )
        edit_url = reverse('memories:person_edit', kwargs={'person_id': person.id})
        response = self.client.post(edit_url, {
            'name': 'Rahul (Grandson)',
            'relationship': 'Grandchild',
            'short_description': 'Updated cricket story',
        })
        self.assertRedirects(response, reverse('memories:caregiver_overview_patient', kwargs={'patient_id': self.patient.id}))
        person.refresh_from_db()
        self.assertEqual(person.name, 'Rahul (Grandson)')
        self.assertEqual(person.short_description, 'Updated cricket story')

    def test_caregiver_delete_memory(self):
        self.client.force_login(self.caregiver)
        memory = LifeMemory.objects.create(
            patient=self.patient,
            title='Delete Me Story',
            category=LifeMemory.Category.OTHER,
            description='Temporary story',
            created_by=self.caregiver
        )
        delete_url = reverse('memories:memory_delete', kwargs={'memory_id': memory.id})
        response = self.client.post(delete_url)
        self.assertRedirects(response, reverse('memories:caregiver_overview_patient', kwargs={'patient_id': self.patient.id}))
        self.assertFalse(LifeMemory.objects.filter(id=memory.id).exists())


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class MemoriesAccessAndIsolationTests(TestCase):
    """Tests patient viewing permissions, caregiver upload permissions, and cross-patient isolation."""

    def setUp(self):
        self.client = Client()
        # Caregiver & Patient 1
        self.cg_1 = User.objects.create_user(username='cg_1', password='pw', role=User.Role.CAREGIVER)
        self.pt_user_1 = User.objects.create_user(username='pt_1', password='pw', role=User.Role.PATIENT)
        self.patient_1 = PatientProfile.objects.create(user=self.pt_user_1, age=74, emergency_contact_name='C1', emergency_contact_number='1')
        CaregiverPatientRelationship.objects.create(caregiver=self.cg_1, patient=self.patient_1)

        # Caregiver & Patient 2
        self.cg_2 = User.objects.create_user(username='cg_2', password='pw', role=User.Role.CAREGIVER)
        self.pt_user_2 = User.objects.create_user(username='pt_2', password='pw', role=User.Role.PATIENT)
        self.patient_2 = PatientProfile.objects.create(user=self.pt_user_2, age=81, emergency_contact_name='C2', emergency_contact_number='2')
        CaregiverPatientRelationship.objects.create(caregiver=self.cg_2, patient=self.patient_2)

        # Patient 1's records
        self.person_1 = FamiliarPerson.objects.create(
            patient=self.patient_1,
            name='Patient 1 Daughter',
            relationship='Daughter',
            photograph=create_dummy_image('p1.jpg'),
            short_description='Story 1',
            created_by=self.cg_1
        )
        self.memory_1 = LifeMemory.objects.create(
            patient=self.patient_1,
            title='Patient 1 Hornbill Festival',
            category=LifeMemory.Category.CULTURAL_FESTIVAL,
            festival_name='Hornbill Festival',
            description='Visiting Kisama village in Nagaland.',
            created_by=self.cg_1
        )

    def test_patient_can_view_own_people_and_stories(self):
        self.client.force_login(self.pt_user_1)

        # People I Know view
        resp_people = self.client.get(reverse('memories:patient_people'))
        self.assertEqual(resp_people.status_code, 200)
        self.assertContains(resp_people, 'Patient 1 Daughter')

        # Life Stories view
        resp_stories = self.client.get(reverse('memories:patient_stories'))
        self.assertEqual(resp_stories.status_code, 200)
        self.assertContains(resp_stories, 'Hornbill Festival')

    def test_cross_patient_data_isolation(self):
        # Patient 2 viewing their album MUST NOT see Patient 1's people or stories
        self.client.force_login(self.pt_user_2)

        resp_people = self.client.get(reverse('memories:patient_people'))
        self.assertNotContains(resp_people, 'Patient 1 Daughter')

        resp_stories = self.client.get(reverse('memories:patient_stories'))
        self.assertNotContains(resp_stories, 'Hornbill Festival')

    def test_cross_caregiver_access_prevented(self):
        # Caregiver 2 attempts to edit Caregiver 1's patient's person
        self.client.force_login(self.cg_2)
        resp_edit_person = self.client.get(reverse('memories:person_edit', kwargs={'person_id': self.person_1.id}))
        self.assertEqual(resp_edit_person.status_code, 404)

        # Caregiver 2 attempts to edit Caregiver 1's patient's memory
        resp_edit_memory = self.client.get(reverse('memories:memory_edit', kwargs={'memory_id': self.memory_1.id}))
        self.assertEqual(resp_edit_memory.status_code, 404)

    def test_unauthenticated_access_redirects(self):
        response = self.client.get(reverse('memories:patient_people'))
        self.assertIn(reverse('accounts:login'), response.url)
        response = self.client.get(reverse('memories:caregiver_overview'))
        self.assertIn(reverse('accounts:login'), response.url)
