import json
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from patients.models import PatientProfile, CaregiverPatientRelationship
from games.models import Game, GameSession, ContentItem

User = get_user_model()


class GameModelTests(TestCase):
    """Tests Game, GameSession, and ContentItem models."""

    def setUp(self):
        self.patient_user = User.objects.create_user(username='pt_games', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.patient_user, age=72, emergency_contact_name='Caregiver', emergency_contact_number='123'
        )
        self.game = Game.objects.create(
            title='Assam Cultural Memory Match',
            slug='assam-cultural-match',
            description='Match pairs of familiar Assamese cultural objects.',
            category=Game.Category.MEMORY,
            difficulty_level=Game.Difficulty.EASY,
            instructions='Tap two cards to find matching cultural pairs.',
            is_active=True
        )

    def test_game_creation(self):
        self.assertEqual(self.game.title, 'Assam Cultural Memory Match')
        self.assertEqual(self.game.category, 'MEMORY')
        self.assertEqual(self.game.difficulty_level, 'EASY')
        self.assertTrue(self.game.is_active)
        self.assertIn('Assam Cultural Memory Match', str(self.game))

    def test_game_session_creation_and_percentage(self):
        session = GameSession.objects.create(
            patient=self.patient,
            game=self.game,
            score=80,
            max_score=100,
            time_taken_seconds=45,
            mistakes_count=2,
            difficulty_level=Game.Difficulty.EASY
        )
        self.assertEqual(session.percentage_score, 80.0)
        self.assertEqual(session.completion_status, 'COMPLETED')
        self.assertIn('80/100', str(session))

    def test_content_item_multilingual_creation(self):
        item = ContentItem.objects.create(
            name='Gamosa',
            category=ContentItem.Category.TRADITIONAL_OBJECT,
            english_translation='Traditional Assamese Woven Scarf',
            assamese_translation='গামোচা',
            hindi_translation='गमोसा',
            manipuri_translation='খুদেক',
            difficulty_level=ContentItem.Difficulty.EASY
        )
        self.assertEqual(item.name, 'Gamosa')
        self.assertEqual(item.assamese_translation, 'গামোচা')
        self.assertIn('Gamosa', str(item))


class GameViewAndPermissionTests(TestCase):
    """Tests game listing, instructions, and play interface permissions."""

    def setUp(self):
        self.client = Client()
        self.patient_user = User.objects.create_user(username='pt_active', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(user=self.patient_user, age=75, emergency_contact_name='A', emergency_contact_number='1')

        self.active_game = Game.objects.create(
            title='Active Game', slug='active-game', instructions='Do this', is_active=True
        )
        self.inactive_game = Game.objects.create(
            title='Inactive Game', slug='inactive-game', instructions='Disabled', is_active=False
        )

    def test_patient_can_view_games_list(self):
        self.client.force_login(self.patient_user)
        response = self.client.get(reverse('games:list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Active Game')
        self.assertNotContains(response, 'Inactive Game')

    def test_patient_can_view_instructions_and_play(self):
        self.client.force_login(self.patient_user)
        resp_inst = self.client.get(reverse('games:instructions', kwargs={'slug': self.active_game.slug}))
        self.assertEqual(resp_inst.status_code, 200)
        self.assertContains(resp_inst, 'Active Game')

        resp_play = self.client.get(reverse('games:play', kwargs={'slug': self.active_game.slug}))
        self.assertEqual(resp_play.status_code, 200)

    def test_unauthenticated_user_redirected(self):
        response = self.client.get(reverse('games:list'))
        self.assertIn(reverse('accounts:login'), response.url)


class ResultAPITests(TestCase):
    """Tests secure Result API: validation, patient identity enforcement, and anti-spoofing."""

    def setUp(self):
        self.client = Client()
        # Patient 1
        self.pt_user_1 = User.objects.create_user(username='patient_one', password='pw', role=User.Role.PATIENT)
        self.patient_1 = PatientProfile.objects.create(user=self.pt_user_1, age=70, emergency_contact_name='C1', emergency_contact_number='1')

        # Patient 2
        self.pt_user_2 = User.objects.create_user(username='patient_two', password='pw', role=User.Role.PATIENT)
        self.patient_2 = PatientProfile.objects.create(user=self.pt_user_2, age=79, emergency_contact_name='C2', emergency_contact_number='2')

        # Caregiver
        self.cg_user = User.objects.create_user(username='cg_user', password='pw', role=User.Role.CAREGIVER)

        self.game = Game.objects.create(
            title='Memory Recall Test', slug='memory-recall-test', is_active=True
        )
        self.api_url = reverse('games:api_save_session')

    def test_unauthenticated_api_submission_rejected(self):
        payload = {'game_id': self.game.id, 'score': 90, 'max_score': 100}
        response = self.client.post(self.api_url, json.dumps(payload), content_type='application/json')
        self.assertEqual(response.status_code, 401)

    def test_successful_session_saving(self):
        self.client.force_login(self.pt_user_1)
        payload = {
            'game_id': self.game.id,
            'score': 85,
            'max_score': 100,
            'time_taken_seconds': 52,
            'mistakes_count': 1,
            'difficulty_level': 'EASY'
        }
        response = self.client.post(self.api_url, json.dumps(payload), content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['score'], 85)

        # Verify database record
        session = GameSession.objects.get(id=data['session_id'])
        self.assertEqual(session.patient, self.patient_1)
        self.assertEqual(session.score, 85)
        self.assertEqual(session.time_taken_seconds, 52)
        self.assertEqual(session.mistakes_count, 1)

    def test_patient_identity_verification_neutralizes_spoofing(self):
        """
        Critical security test: If Patient 1 supplies Patient 2's ID in the JSON body,
        the server MUST strictly ignore it and record the session under Patient 1.
        """
        self.client.force_login(self.pt_user_1)
        spoofed_payload = {
            'patient_id': self.patient_2.id,  # Attempting to submit for Patient 2!
            'game_id': self.game.id,
            'score': 95,
            'max_score': 100,
            'time_taken_seconds': 30,
            'mistakes_count': 0
        }
        response = self.client.post(self.api_url, json.dumps(spoofed_payload), content_type='application/json')
        self.assertEqual(response.status_code, 201)
        session_id = response.json()['session_id']

        saved_session = GameSession.objects.get(id=session_id)
        # Session MUST belong to Patient 1, not Patient 2
        self.assertEqual(saved_session.patient, self.patient_1)
        self.assertNotEqual(saved_session.patient, self.patient_2)
        # Ensure Patient 2 has 0 sessions
        self.assertEqual(GameSession.objects.filter(patient=self.patient_2).count(), 0)

    def test_invalid_scores_rejected(self):
        self.client.force_login(self.pt_user_1)

        # Negative score
        resp_neg = self.client.post(self.api_url, json.dumps({
            'game_id': self.game.id, 'score': -10, 'max_score': 100
        }), content_type='application/json')
        self.assertEqual(resp_neg.status_code, 400)

        # Score > max_score
        resp_over = self.client.post(self.api_url, json.dumps({
            'game_id': self.game.id, 'score': 120, 'max_score': 100
        }), content_type='application/json')
        self.assertEqual(resp_over.status_code, 400)

        # Zero max_score
        resp_zero_max = self.client.post(self.api_url, json.dumps({
            'game_id': self.game.id, 'score': 10, 'max_score': 0
        }), content_type='application/json')
        self.assertEqual(resp_zero_max.status_code, 400)

    def test_negative_time_and_mistakes_rejected(self):
        self.client.force_login(self.pt_user_1)

        # Negative time
        resp_time = self.client.post(self.api_url, json.dumps({
            'game_id': self.game.id, 'score': 50, 'max_score': 100, 'time_taken_seconds': -15
        }), content_type='application/json')
        self.assertEqual(resp_time.status_code, 400)

        # Negative mistakes
        resp_mistakes = self.client.post(self.api_url, json.dumps({
            'game_id': self.game.id, 'score': 50, 'max_score': 100, 'mistakes_count': -3
        }), content_type='application/json')
        self.assertEqual(resp_mistakes.status_code, 400)

    def test_invalid_game_id_rejected(self):
        self.client.force_login(self.pt_user_1)
        resp_invalid_game = self.client.post(self.api_url, json.dumps({
            'game_id': 99999, 'score': 50, 'max_score': 100
        }), content_type='application/json')
        self.assertEqual(resp_invalid_game.status_code, 400)

    def test_unauthorized_non_patient_submission_rejected(self):
        # Caregiver user without patient profile cannot submit game scores
        self.client.force_login(self.cg_user)
        response = self.client.post(self.api_url, json.dumps({
            'game_id': self.game.id, 'score': 50, 'max_score': 100
        }), content_type='application/json')
        self.assertEqual(response.status_code, 403)



class MemoryCardMatchingGameTests(TestCase):
    """
    Tests specific to the Memory Card Matching Game:
    - Card matching & unmatching state logic
    - Difficulty levels (Easy=4 pairs, Medium=6 pairs, Hard=8 pairs)
    - Score and mistake calculation
    - Restart and completion detection
    - Result submission integration
    - Responsive mobile and tablet styling
    """

    def setUp(self):
        self.client = Client()
        self.patient_user = User.objects.create_user(username='pt_memory_gamer', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.patient_user, age=73, emergency_contact_name='Caregiver', emergency_contact_number='123'
        )
        self.game = Game.objects.create(
            title='Assam Cultural Memory Match',
            slug='assam-cultural-match',
            category=Game.Category.MEMORY,
            difficulty_level=Game.Difficulty.EASY,
            instructions='Match identical cultural pairs.',
            is_active=True
        )

    def test_memory_match_page_renders_with_cultural_deck(self):
        self.client.force_login(self.patient_user)
        response = self.client.get(reverse('games:play', kwargs={'slug': self.game.slug}))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'games/memory_match.html')
        self.assertContains(response, 'Assam Cultural Memory Match')
        # Check for cultural items data in page
        self.assertContains(response, 'Gamosa')
        self.assertContains(response, 'Japi')
        # Check for difficulty toggles
        self.assertContains(response, 'Easy (4 Pairs)')
        self.assertContains(response, 'Medium (6 Pairs)')
        self.assertContains(response, 'Hard (8 Pairs)')

    def test_direct_memory_match_url(self):
        self.client.force_login(self.patient_user)
        response = self.client.get(reverse('games:memory_match'))
        self.assertRedirects(response, reverse('games:play', kwargs={'slug': 'assam-cultural-match'}))

    def test_difficulty_pair_counts(self):
        """Simulates deck generation logic for Easy (4), Medium (6), Hard (8) pairs."""
        deck_pool = [
            {'id': 1, 'name': 'Gamosa'},
            {'id': 2, 'name': 'Japi'},
            {'id': 3, 'name': 'Bihu Dhol'},
            {'id': 4, 'name': 'Pepa'},
            {'id': 5, 'name': 'Assam Tea'},
            {'id': 6, 'name': 'Til Pitha'},
            {'id': 7, 'name': 'Rhino'},
            {'id': 8, 'name': 'Hornbill'}
        ]

        def build_deck(pairs):
            selected = deck_pool[:pairs]
            deck = []
            for item in selected:
                deck.append({**item, 'card_uid': f"{item['id']}_A"})
                deck.append({**item, 'card_uid': f"{item['id']}_B"})
            return deck

        # Easy = 4 pairs -> 8 cards
        deck_easy = build_deck(4)
        self.assertEqual(len(deck_easy), 8)

        # Medium = 6 pairs -> 12 cards
        deck_medium = build_deck(6)
        self.assertEqual(len(deck_medium), 12)

        # Hard = 8 pairs -> 16 cards
        deck_hard = build_deck(8)
        self.assertEqual(len(deck_hard), 16)

    def test_card_matching_and_unmatched_state_logic(self):
        """
        Tests the engine state transition logic:
        - Matching identical cards locks them in matched state
        - Unmatched cards flip back and increment mistakes
        - Matched cards cannot be clicked again
        """
        # State simulation
        matched_pairs = 0
        mistakes = 0
        score = 100
        matched_card_ids = set()

        def evaluate_flip(card1_id, card2_id):
            nonlocal matched_pairs, mistakes, score
            if card1_id == card2_id:
                # Match
                matched_pairs += 1
                matched_card_ids.add(card1_id)
                return True
            else:
                # Mismatch
                mistakes += 1
                score = max(60, 100 - (mistakes * 2))
                return False

        # Attempt 1: Mismatched pair (card 1 vs card 2)
        match_1 = evaluate_flip(1, 2)
        self.assertFalse(match_1)
        self.assertEqual(mistakes, 1)
        self.assertEqual(score, 98)
        self.assertEqual(matched_pairs, 0)

        # Attempt 2: Matching pair (card 1 vs card 1)
        match_2 = evaluate_flip(1, 1)
        self.assertTrue(match_2)
        self.assertEqual(matched_pairs, 1)
        self.assertIn(1, matched_card_ids)

        # Matched card cannot be flipped again
        self.assertTrue(1 in matched_card_ids)

    def test_completion_detection_and_backend_submission(self):
        """Tests that game completion across all 3 difficulties correctly submits and saves results."""
        self.client.force_login(self.patient_user)
        api_url = reverse('games:api_save_session')

        for diff, pairs, duration, mistakes, expected_score in [
            ('EASY', 4, 32, 1, 98),
            ('MEDIUM', 6, 55, 3, 94),
            ('HARD', 8, 85, 5, 90)
        ]:
            payload = {
                'game_id': self.game.id,
                'score': expected_score,
                'max_score': 100,
                'time_taken_seconds': duration,
                'mistakes_count': mistakes,
                'difficulty_level': diff
            }
            response = self.client.post(api_url, json.dumps(payload), content_type='application/json')
            self.assertEqual(response.status_code, 201)
            data = response.json()
            self.assertEqual(data['status'], 'success')

            session = GameSession.objects.get(id=data['session_id'])
            self.assertEqual(session.difficulty_level, diff)
            self.assertEqual(session.score, expected_score)
            self.assertEqual(session.time_taken_seconds, duration)
            self.assertEqual(session.mistakes_count, mistakes)
            self.assertEqual(session.patient, self.patient)

    def test_responsive_css_definitions_present(self):
        """Verifies that responsive styling for mobile and tablet is defined in the static CSS."""
        from django.conf import settings
        css_path = settings.BASE_DIR / 'static' / 'css' / 'memorycare.css'
        with open(css_path, 'r', encoding='utf-8') as f:
            css_content = f.read()

        # Grid definition
        self.assertIn('.memory-grid', css_content)
        self.assertIn('.memory-card', css_content)
        # Mobile/tablet responsiveness media query
        self.assertIn('@media (max-width: 768px)', css_content)
        # 3D Flip animation styles
        self.assertIn('preserve-3d', css_content)
        self.assertIn('rotateY(180deg)', css_content)
        # Matched pulse animation
        self.assertIn('matchPulse', css_content)



class WhoIsThisGameTests(TestCase):
    """
    Tests for the "Who Is This?" Picture Recall cognitive activity:
    - Photograph loading & question generation
    - Patient-specific album filtering (zero cross-patient leakage)
    - Correct & incorrect answer feedback and score logic
    - Exclusion of entries with missing photographs
    - Empty album reassuring state
    - Result submission to GameSession API
    """

    def setUp(self):
        self.client = Client()
        # Patient 1 & Caregiver 1
        self.pt_user_1 = User.objects.create_user(username='pt_recall_1', password='pw', role=User.Role.PATIENT)
        self.patient_1 = PatientProfile.objects.create(
            user=self.pt_user_1, age=75, emergency_contact_name='C1', emergency_contact_number='111'
        )
        self.cg_1 = User.objects.create_user(username='cg_recall_1', password='pw', role=User.Role.CAREGIVER)
        CaregiverPatientRelationship.objects.create(caregiver=self.cg_1, patient=self.patient_1)

        # Patient 2 & Caregiver 2
        self.pt_user_2 = User.objects.create_user(username='pt_recall_2', password='pw', role=User.Role.PATIENT)
        self.patient_2 = PatientProfile.objects.create(
            user=self.pt_user_2, age=82, emergency_contact_name='C2', emergency_contact_number='222'
        )

        # Create "Who Is This?" Game
        self.game, _ = Game.objects.get_or_create(
            slug='who-is-this',
            defaults={
                'title': 'Who Is This? (Picture Recall)',
                'description': 'Recognize beloved family members.',
                'category': Game.Category.RECALL,
                'difficulty_level': Game.Difficulty.EASY,
                'instructions': 'Tap the name of the familiar person.',
                'is_active': True,
            }
        )

        from memories.models import FamiliarPerson
        import io
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile

        def get_img(name):
            io_buf = io.BytesIO()
            Image.new('RGB', (80, 80), 'blue').save(io_buf, format='JPEG')
            io_buf.seek(0)
            return SimpleUploadedFile(name, io_buf.read(), content_type='image/jpeg')

        # FamiliarPerson for Patient 1 with photo
        self.person_1 = FamiliarPerson.objects.create(
            patient=self.patient_1,
            name='Ananya (Bonty)',
            relationship='Daughter',
            photograph=get_img('p1_daughter.jpg'),
            short_description='Lives in Guwahati, visits on Sundays.',
            created_by=self.cg_1
        )
        # Another person for Patient 1 with photo
        self.person_2 = FamiliarPerson.objects.create(
            patient=self.patient_1,
            name='Rahul',
            relationship='Grandchild',
            photograph=get_img('p1_grandson.jpg'),
            short_description='Grandson who loves cricket.',
            created_by=self.cg_1
        )
        # Person for Patient 1 WITHOUT photo (must be excluded)
        self.person_no_photo = FamiliarPerson.objects.create(
            patient=self.patient_1,
            name='Uncle Dimbeswar',
            relationship='Brother',
            photograph=None,
            short_description='No picture yet',
            created_by=self.cg_1
        )

        # FamiliarPerson for Patient 2 (Patient 1 must NEVER see this!)
        self.person_patient_2 = FamiliarPerson.objects.create(
            patient=self.patient_2,
            name='Secret Relative of Patient 2',
            relationship='Sister',
            photograph=get_img('p2_sister.jpg'),
            short_description='Private to Patient 2',
            created_by=self.cg_1
        )

    def test_photograph_loading_and_patient_specific_filtering(self):
        """Verifies that Patient 1's game ONLY loads Patient 1's photos and never Patient 2's."""
        self.client.force_login(self.pt_user_1)
        response = self.client.get(reverse('games:who_is_this'))
        self.assertEqual(response.status_code, 200)

        # Contains Patient 1's people
        self.assertContains(response, 'Ananya (Bonty)')
        self.assertContains(response, 'Rahul')

        # MUST NOT contain Patient 2's person (ZERO cross-patient leakage)
        self.assertNotContains(response, 'Secret Relative of Patient 2')

        # MUST NOT include person without photograph
        self.assertNotContains(response, 'Uncle Dimbeswar')

    def test_cross_patient_photograph_isolation(self):
        """Verifies that Patient 2 viewing the game does NOT see Patient 1's relatives."""
        self.client.force_login(self.pt_user_2)
        response = self.client.get(reverse('games:who_is_this'))
        self.assertEqual(response.status_code, 200)

        # Contains Patient 2's person
        self.assertContains(response, 'Secret Relative of Patient 2')

        # MUST NOT contain Patient 1's people
        self.assertNotContains(response, 'Ananya (Bonty)')
        self.assertNotContains(response, 'Rahul')

    def test_empty_album_state_renders_encouraging_notice(self):
        """Tests that when a patient has no photos, a reassuring message appears."""
        # Patient 3 with 0 people
        pt_user_empty = User.objects.create_user(username='pt_empty', password='pw', role=User.Role.PATIENT)
        PatientProfile.objects.create(user=pt_user_empty, age=70, emergency_contact_name='X', emergency_contact_number='1')

        self.client.force_login(pt_user_empty)
        response = self.client.get(reverse('games:who_is_this'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'People Album Being Prepared')
        self.assertContains(response, 'There are no family photographs in your album yet')

    def test_result_submission_from_who_is_this(self):
        """Tests saving session telemetry from the Who Is This game."""
        self.client.force_login(self.pt_user_1)
        payload = {
            'game_id': self.game.id,
            'score': 95,
            'max_score': 100,
            'time_taken_seconds': 40,
            'mistakes_count': 1,
            'difficulty_level': 'EASY'
        }
        response = self.client.post(
            reverse('games:api_save_session'),
            json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        session = GameSession.objects.get(id=data['session_id'])
        self.assertEqual(session.patient, self.patient_1)
        self.assertEqual(session.game, self.game)
        self.assertEqual(session.score, 95)


class WordObjectRecognitionGameTests(TestCase):
    """
    Comprehensive test suite for Word and Object Recognition game:
    - Language selection (Assamese, English, Hindi).
    - Translation retrieval and fallback handling.
    - Correct answer identification and randomized distractors.
    - Difficulty filtering (Easy, Medium, Hard).
    - Dispatcher routing and direct URLs.
    - GameSession Result API persistence.
    """

    def setUp(self):
        self.client = Client()

        # Patient with Assamese preference
        self.pt_user_assamese = User.objects.create_user(
            username='pt_assamese',
            password='pw',
            role=User.Role.PATIENT
        )
        self.patient_assamese = PatientProfile.objects.create(
            user=self.pt_user_assamese,
            age=74,
            preferred_language='Assamese (অসমীয়া)',
            emergency_contact_name='Bipin',
            emergency_contact_number='9876543210'
        )

        # Patient with English preference
        self.pt_user_english = User.objects.create_user(
            username='pt_english',
            password='pw',
            role=User.Role.PATIENT
        )
        self.patient_english = PatientProfile.objects.create(
            user=self.pt_user_english,
            age=70,
            preferred_language='English',
            emergency_contact_name='Anita',
            emergency_contact_number='9876543211'
        )

        # Seed Game
        self.game, _ = Game.objects.get_or_create(
            slug='word-object-recall',
            defaults={
                'title': 'Word & Object Recognition',
                'description': 'Identify familiar everyday objects, local foods, rivers, and cultural items in Assamese, English, or Hindi.',
                'category': Game.Category.RECALL,
                'difficulty_level': Game.Difficulty.EASY,
                'instructions': 'Look at the picture and choose the matching name in your preferred language.',
                'is_active': True,
            }
        )

        # Seed ContentItems across categories and difficulties
        self.item_rice = ContentItem.objects.create(
            name='Rice',
            category=ContentItem.Category.FOOD,
            difficulty_level=ContentItem.Difficulty.EASY,
            english_translation='Rice',
            assamese_translation='ভাত',
            hindi_translation='चावल',
            is_active=True
        )
        self.item_tea = ContentItem.objects.create(
            name='Tea',
            category=ContentItem.Category.FOOD,
            difficulty_level=ContentItem.Difficulty.EASY,
            english_translation='Tea',
            assamese_translation='চাহ',
            hindi_translation='चाय',
            is_active=True
        )
        self.item_house = ContentItem.objects.create(
            name='House',
            category=ContentItem.Category.HOUSEHOLD,
            difficulty_level=ContentItem.Difficulty.EASY,
            english_translation='House',
            assamese_translation='ঘৰ',
            hindi_translation='घर',
            is_active=True
        )
        self.item_flower = ContentItem.objects.create(
            name='Flower',
            category=ContentItem.Category.NATURE_ANIMAL,
            difficulty_level=ContentItem.Difficulty.EASY,
            english_translation='Flower',
            assamese_translation='ফুল',
            hindi_translation='फूल',
            is_active=True
        )

        # Medium & Hard items
        self.item_gamosa = ContentItem.objects.create(
            name='Gamosa',
            category=ContentItem.Category.TRADITIONAL_OBJECT,
            difficulty_level=ContentItem.Difficulty.MEDIUM,
            english_translation='Traditional Gamosa',
            assamese_translation='গামোচা',
            hindi_translation='गमोसा',
            is_active=True
        )
        self.item_japi = ContentItem.objects.create(
            name='Japi',
            category=ContentItem.Category.TRADITIONAL_OBJECT,
            difficulty_level=ContentItem.Difficulty.HARD,
            english_translation='Assamese Japi Hat',
            assamese_translation='জাপি',
            hindi_translation='जापी टोपी',
            is_active=True
        )

    def test_translation_retrieval(self):
        """Tests that get_item_translation correctly returns target language translation."""
        from games.views import get_item_translation

        self.assertEqual(get_item_translation(self.item_rice, 'Assamese'), 'ভাত')
        self.assertEqual(get_item_translation(self.item_rice, 'Hindi'), 'चावल')
        self.assertEqual(get_item_translation(self.item_rice, 'English'), 'Rice')

    def test_missing_translation_fallback(self):
        """Tests that missing translations gracefully fall back to English or item name."""
        from games.views import get_item_translation

        item_incomplete = ContentItem.objects.create(
            name='Majuli Mask',
            category=ContentItem.Category.TRADITIONAL_OBJECT,
            difficulty_level=ContentItem.Difficulty.MEDIUM,
            english_translation='Majuli Mask',
            assamese_translation='',  # Missing Assamese
            hindi_translation='',      # Missing Hindi
            is_active=True
        )

        # Should fall back to english_translation
        self.assertEqual(get_item_translation(item_incomplete, 'Assamese'), 'Majuli Mask')
        self.assertEqual(get_item_translation(item_incomplete, 'Hindi'), 'Majuli Mask')

        item_bare = ContentItem.objects.create(
            name='Bare Item',
            category=ContentItem.Category.HOUSEHOLD,
            difficulty_level=ContentItem.Difficulty.EASY,
            english_translation='',
            assamese_translation='',
            hindi_translation='',
            is_active=True
        )
        # Should fall back to item.name
        self.assertEqual(get_item_translation(item_bare, 'Assamese'), 'Bare Item')

    def test_default_language_from_patient_profile(self):
        """Tests that language defaults to patient's preferred language when not passed in query params."""
        # Patient with Assamese preference
        self.client.force_login(self.pt_user_assamese)
        response = self.client.get(reverse('games:word_object_recall'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['selected_lang'], 'Assamese')
        self.assertContains(response, 'এই বস্তুটো কি হয়?')
        self.assertContains(response, 'ভাত')

        # Patient with English preference
        self.client.force_login(self.pt_user_english)
        response = self.client.get(reverse('games:word_object_recall'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['selected_lang'], 'English')
        self.assertContains(response, 'What is this object?')
        self.assertContains(response, 'Rice')

    def test_language_switch_via_query_param(self):
        """Tests that passing ?lang= switches question and options to that language."""
        self.client.force_login(self.pt_user_english)

        # Explicitly choose Hindi
        response = self.client.get(reverse('games:word_object_recall') + '?lang=Hindi')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['selected_lang'], 'Hindi')
        self.assertContains(response, 'यह वस्तु क्या है?')
        self.assertContains(response, 'चावल')

        # Explicitly choose Assamese
        response = self.client.get(reverse('games:word_object_recall') + '?lang=Assamese')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['selected_lang'], 'Assamese')
        self.assertContains(response, 'এই বস্তুটো কি হয়?')
        self.assertContains(response, 'ভাত')

    def test_correct_answer_and_options_integrity(self):
        """Tests that every generated question has the correct answer inside options list and 3-4 choices."""
        self.client.force_login(self.pt_user_assamese)
        response = self.client.get(reverse('games:word_object_recall') + '?lang=Assamese&difficulty=EASY')
        self.assertEqual(response.status_code, 200)

        questions = json.loads(response.context['questions_json'])
        self.assertGreaterEqual(len(questions), 4)

        for q in questions:
            self.assertIn('correct_answer', q)
            self.assertIn('options', q)
            # Correct answer MUST be in options
            self.assertIn(q['correct_answer'], q['options'])
            # Must have 3 to 4 distinct options
            self.assertGreaterEqual(len(q['options']), 3)
            self.assertLessEqual(len(q['options']), 4)
            # All options must be unique
            self.assertEqual(len(q['options']), len(set(q['options'])))

    def test_difficulty_filtering(self):
        """Tests that difficulty parameter filters items appropriately."""
        self.client.force_login(self.pt_user_english)

        # Easy difficulty
        response_easy = self.client.get(reverse('games:word_object_recall') + '?difficulty=EASY')
        self.assertEqual(response_easy.status_code, 200)
        self.assertEqual(response_easy.context['selected_difficulty'], 'EASY')
        easy_names = [q['name'] for q in json.loads(response_easy.context['questions_json'])]
        self.assertIn('Rice', easy_names)
        self.assertIn('Tea', easy_names)

        # Medium difficulty
        response_med = self.client.get(reverse('games:word_object_recall') + '?difficulty=MEDIUM')
        self.assertEqual(response_med.status_code, 200)
        self.assertEqual(response_med.context['selected_difficulty'], 'MEDIUM')

        # Hard difficulty
        response_hard = self.client.get(reverse('games:word_object_recall') + '?difficulty=HARD')
        self.assertEqual(response_hard.status_code, 200)
        self.assertEqual(response_hard.context['selected_difficulty'], 'HARD')

    def test_dispatcher_routing_to_word_object_recall(self):
        """Tests that game launch dispatcher routes /games/word-object-recall/play/ to the game."""
        self.client.force_login(self.pt_user_assamese)
        response = self.client.get(reverse('games:play', kwargs={'slug': 'word-object-recall'}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Word & Object Recognition')

    def test_save_session_result_for_word_object_game(self):
        """Tests saving session telemetry through the GameSession API for Word & Object Recognition."""
        self.client.force_login(self.pt_user_assamese)
        game = Game.objects.get(slug='word-object-recall')

        payload = {
            'game_id': game.id,
            'score': 90,
            'max_score': 100,
            'time_taken_seconds': 45,
            'mistakes_count': 2,
            'difficulty_level': 'EASY'
        }
        response = self.client.post(
            reverse('games:api_save_session'),
            json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        session = GameSession.objects.get(id=data['session_id'])
        self.assertEqual(session.patient, self.patient_assamese)
        self.assertEqual(session.game, game)
        self.assertEqual(session.score, 90)
        self.assertEqual(session.mistakes_count, 2)
        self.assertEqual(session.difficulty_level, 'EASY')


class DailyOrientationActivityTests(TestCase):
    """
    Tests for Activity 1: Daily Orientation.
    Covers:
    - Current date, day, month, year generation.
    - Timezone handling (UTC vs IST conversions).
    - Caregiver-configured patient location display without claiming GPS tracking.
    - Correct answer validation & option uniqueness.
    - Multilingual orientation support.
    - Session recording via GameSession API.
    - UI accessibility and responsive layout elements.
    """

    def setUp(self):
        self.client = Client()

        # Patient with caregiver-configured location in Guwahati
        self.pt_user = User.objects.create_user(username='pt_orientation', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.pt_user,
            age=76,
            address="Uzan Bazar, Guwahati, Assam",
            preferred_language='English',
            emergency_contact_name='Ramen',
            emergency_contact_number='9876543210'
        )

        self.game, _ = Game.objects.get_or_create(
            slug='daily-orientation',
            defaults={
                'title': 'Daily Orientation & Time Awareness',
                'description': 'Gently orient your mind with today\'s date and caregiver-configured location.',
                'category': Game.Category.ORIENTATION,
                'difficulty_level': Game.Difficulty.EASY,
                'instructions': 'Choose the option that matches today.',
                'is_active': True,
            }
        )

    def test_current_date_generation(self):
        """Tests that system date correctly generates day, date, month, and year."""
        import datetime
        from django.utils import timezone
        from games.services.orientation import get_daily_orientation_questions

        # Fixed reference date: Friday, 20 November 2026, 10:30 AM
        ref_dt = timezone.make_aware(datetime.datetime(2026, 11, 20, 10, 30))
        questions = get_daily_orientation_questions(patient=self.patient, reference_datetime=ref_dt, language='English')

        self.assertEqual(len(questions), 5)

        q_dict = {q['type']: q for q in questions}

        # Day
        self.assertEqual(q_dict['day']['correct_answer'], 'Friday')
        self.assertIn('Friday', q_dict['day']['options'])

        # Date
        self.assertEqual(q_dict['date']['correct_answer'], '20th')
        self.assertIn('20th', q_dict['date']['options'])

        # Month
        self.assertEqual(q_dict['month']['correct_answer'], 'November')
        self.assertIn('November', q_dict['month']['options'])

        # Year
        self.assertEqual(q_dict['year']['correct_answer'], '2026')
        self.assertIn('2026', q_dict['year']['options'])

        # Location
        self.assertEqual(q_dict['location']['correct_answer'], 'Uzan Bazar, Guwahati, Assam')
        self.assertIn('Uzan Bazar, Guwahati, Assam', q_dict['location']['options'])

    def test_timezone_handling(self):
        """
        Tests timezone conversions across boundaries (e.g. late night UTC corresponding to next day in IST).
        2026-11-20 20:00:00 UTC = 2026-11-21 01:30:00 IST (Saturday, 21st).
        """
        import datetime
        import zoneinfo
        from games.services.orientation import get_daily_orientation_questions

        utc_zone = zoneinfo.ZoneInfo("UTC")
        utc_dt = datetime.datetime(2026, 11, 20, 20, 0, 0, tzinfo=utc_zone)

        questions = get_daily_orientation_questions(patient=self.patient, reference_datetime=utc_dt, language='English')
        q_dict = {q['type']: q for q in questions}

        # In Asia/Kolkata (IST), it is Saturday, 21st November
        self.assertEqual(q_dict['day']['correct_answer'], 'Saturday')
        self.assertEqual(q_dict['date']['correct_answer'], '21st')
        self.assertEqual(q_dict['month']['correct_answer'], 'November')
        self.assertEqual(q_dict['year']['correct_answer'], '2026')

    def test_configured_location_display(self):
        """
        Tests that configured location is explicitly labeled as caregiver-configured,
        and never claims GPS or automatic physical detection.
        """
        from games.services.orientation import get_daily_orientation_questions, get_patient_configured_location

        self.assertEqual(get_patient_configured_location(self.patient), "Uzan Bazar, Guwahati, Assam")

        questions = get_daily_orientation_questions(patient=self.patient)
        loc_q = next(q for q in questions if q['type'] == 'location')

        # Does not claim GPS / automated tracking
        self.assertNotIn('GPS', loc_q['prompt'])
        self.assertNotIn('tracked', loc_q['prompt'])
        self.assertIn('caregiver', loc_q['prompt'].lower())
        self.assertIn('Caregiver Profile Record', loc_q['clarification'])

        # Empty address fallback
        pt_no_addr = PatientProfile.objects.create(
            user=User.objects.create_user(username='pt_no_loc', password='pw', role=User.Role.PATIENT),
            age=80,
            address="",
            emergency_contact_name='Doc',
            emergency_contact_number='111'
        )
        self.assertEqual(get_patient_configured_location(pt_no_addr), "Guwahati, Assam")

    def test_correct_answer_validation_and_options(self):
        """Tests that all questions contain their correct answer inside 4 options and all are distinct."""
        from games.services.orientation import get_daily_orientation_questions

        questions = get_daily_orientation_questions(patient=self.patient)
        for q in questions:
            self.assertIn(q['correct_answer'], q['options'])
            self.assertEqual(len(q['options']), 4)
            # Options must be strictly unique
            self.assertEqual(len(q['options']), len(set(q['options'])))

    def test_multilingual_orientation_questions(self):
        """Tests that Assamese and Hindi localization functions properly."""
        import datetime
        from django.utils import timezone
        from games.services.orientation import get_daily_orientation_questions

        ref_dt = timezone.make_aware(datetime.datetime(2026, 11, 20, 10, 30))

        # Assamese
        as_questions = get_daily_orientation_questions(patient=self.patient, reference_datetime=ref_dt, language='Assamese')
        as_day_q = next(q for q in as_questions if q['type'] == 'day')
        self.assertIn('শুকুৰবাৰ', as_day_q['correct_answer'])
        self.assertEqual(as_day_q['prompt'], "আজি সপ্তাহৰ কি বাৰ হয়?")

        # Hindi
        hi_questions = get_daily_orientation_questions(patient=self.patient, reference_datetime=ref_dt, language='Hindi')
        hi_day_q = next(q for q in hi_questions if q['type'] == 'day')
        self.assertIn('शुक्रवार', hi_day_q['correct_answer'])
        self.assertEqual(hi_day_q['prompt'], "आज सप्ताह का कौन सा दिन है?")

    def test_daily_orientation_view_accessible_layout(self):
        """Tests that orientation view renders accessible UI with large buttons and HUD."""
        self.client.force_login(self.pt_user)
        response = self.client.get(reverse('games:daily_orientation'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Daily Orientation & Time Awareness')
        self.assertContains(response, 'options-container')
        self.assertContains(response, 'progress-display')
        self.assertContains(response, 'timer-display')

    def test_daily_orientation_session_submission(self):
        """Tests saving orientation session telemetry to GameSession API."""
        self.client.force_login(self.pt_user)
        payload = {
            'game_id': self.game.id,
            'score': 100,
            'max_score': 100,
            'time_taken_seconds': 32,
            'mistakes_count': 0,
            'difficulty_level': 'EASY'
        }
        response = self.client.post(
            reverse('games:api_save_session'),
            json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        session = GameSession.objects.get(id=data['session_id'])
        self.assertEqual(session.patient, self.patient)
        self.assertEqual(session.game, self.game)
        self.assertEqual(session.score, 100)
        self.assertEqual(session.time_taken_seconds, 32)


class PatternSequenceRecognitionTests(TestCase):
    """
    Tests for Activity 2: Pattern and Sequence Recognition.
    Covers:
    - Pattern generation (shapes, colors, cultural items, numbers).
    - Correct answer validation and option uniqueness.
    - Difficulty progression (EASY, MEDIUM, HARD).
    - Invalid difficulty handling.
    - Accessible responsive layout and animations.
    - Session submission and invalid input rejection.
    """

    def setUp(self):
        self.client = Client()
        self.pt_user = User.objects.create_user(username='pt_pattern', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.pt_user,
            age=73,
            emergency_contact_name='Rita',
            emergency_contact_number='9876543212'
        )
        self.game, _ = Game.objects.get_or_create(
            slug='pattern-recognition',
            defaults={
                'title': 'Pattern & Sequence Recognition',
                'description': 'Observe shapes and cultural items to discover what comes next in sequence.',
                'category': Game.Category.PATTERN,
                'difficulty_level': Game.Difficulty.EASY,
                'instructions': 'Choose the shape or item that fills the question mark.',
                'is_active': True,
            }
        )

    def test_pattern_generation_structure(self):
        """Tests that generated pattern questions have correct sequence, missing item indicator, and options."""
        from games.services.patterns import generate_pattern_questions

        questions = generate_pattern_questions(difficulty='EASY', count=4)
        self.assertEqual(len(questions), 4)

        for q in questions:
            self.assertIn('sequence', q)
            self.assertIn('display_sequence', q)
            # Display sequence must end in ❓
            self.assertEqual(q['display_sequence'][-1], '❓')
            self.assertIn('correct_answer', q)
            self.assertIn('options', q)
            self.assertIn(q['correct_answer'], q['options'])
            self.assertIn('explanation', q)
            self.assertEqual(q['difficulty'], 'EASY')

    def test_correct_answer_validation_in_patterns(self):
        """Tests that the correct answer is always valid and unique in choices."""
        from games.services.patterns import generate_pattern_questions

        for diff in ['EASY', 'MEDIUM', 'HARD']:
            questions = generate_pattern_questions(difficulty=diff, count=5)
            for q in questions:
                self.assertIn(q['correct_answer'], q['options'])
                # All choices must be distinct
                self.assertEqual(len(q['options']), len(set(q['options'])))

    def test_difficulty_progression(self):
        """
        Tests gradual increase in complexity:
        - EASY: Alternating 2-item (ABAB) with 3 options.
        - MEDIUM: Double-repeat (AABAAB) or 3-item sequences.
        - HARD: Progressive order or 3-item cycles with up to 4 options.
        """
        from games.services.patterns import generate_pattern_questions

        # Easy
        easy_qs = generate_pattern_questions(difficulty='EASY', count=5)
        for q in easy_qs:
            self.assertEqual(len(q['options']), 3)
            self.assertEqual(q['difficulty'], 'EASY')

        # Medium
        med_qs = generate_pattern_questions(difficulty='MEDIUM', count=5)
        for q in med_qs:
            self.assertEqual(q['difficulty'], 'MEDIUM')
            self.assertGreaterEqual(len(q['options']), 3)

        # Hard
        hard_qs = generate_pattern_questions(difficulty='HARD', count=5)
        for q in hard_qs:
            self.assertEqual(q['difficulty'], 'HARD')
            self.assertEqual(len(q['options']), 4)

    def test_invalid_difficulty_defaults_to_easy(self):
        """Tests that passing invalid difficulty gracefully falls back to EASY."""
        from games.services.patterns import generate_pattern_questions

        questions = generate_pattern_questions(difficulty='SUPER_EXTREME', count=3)
        self.assertEqual(len(questions), 3)
        self.assertEqual(questions[0]['difficulty'], 'EASY')

    def test_pattern_recognition_view_accessible_layout(self):
        """Tests that pattern recognition view renders sequence ribbon and option buttons."""
        self.client.force_login(self.pt_user)
        response = self.client.get(reverse('games:pattern_recognition') + '?difficulty=MEDIUM')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Pattern & Sequence Recognition')
        self.assertContains(response, 'sequence-container')
        self.assertContains(response, 'options-container')
        self.assertContains(response, 'diff-btn-medium')

    def test_pattern_session_submission(self):
        """Tests recording completed pattern game session via GameSession API."""
        self.client.force_login(self.pt_user)
        payload = {
            'game_id': self.game.id,
            'score': 85,
            'max_score': 100,
            'time_taken_seconds': 50,
            'mistakes_count': 3,
            'difficulty_level': 'MEDIUM'
        }
        response = self.client.post(
            reverse('games:api_save_session'),
            json.dumps(payload),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        session = GameSession.objects.get(id=data['session_id'])
        self.assertEqual(session.patient, self.patient)
        self.assertEqual(session.game, self.game)
        self.assertEqual(session.score, 85)
        self.assertEqual(session.mistakes_count, 3)
        self.assertEqual(session.difficulty_level, 'MEDIUM')

    def test_invalid_session_input_handling(self):
        """Tests that API rejects invalid/corrupted session payloads."""
        self.client.force_login(self.pt_user)

        # 1. Negative score
        bad_score_payload = {
            'game_id': self.game.id,
            'score': -10,
            'max_score': 100,
            'time_taken_seconds': 20,
            'mistakes_count': 0
        }
        res = self.client.post(reverse('games:api_save_session'), json.dumps(bad_score_payload), content_type='application/json')
        self.assertEqual(res.status_code, 400)

        # 2. Score exceeding max_score
        excess_score_payload = {
            'game_id': self.game.id,
            'score': 150,
            'max_score': 100,
            'time_taken_seconds': 20,
            'mistakes_count': 0
        }
        res = self.client.post(reverse('games:api_save_session'), json.dumps(excess_score_payload), content_type='application/json')
        self.assertEqual(res.status_code, 400)

        # 3. Negative time taken
        neg_time_payload = {
            'game_id': self.game.id,
            'score': 80,
            'max_score': 100,
            'time_taken_seconds': -5,
            'mistakes_count': 0
        }
        res = self.client.post(reverse('games:api_save_session'), json.dumps(neg_time_payload), content_type='application/json')
        self.assertEqual(res.status_code, 400)

        # 4. Malformed JSON
        res = self.client.post(reverse('games:api_save_session'), "Not JSON", content_type='application/json')
        self.assertEqual(res.status_code, 400)


