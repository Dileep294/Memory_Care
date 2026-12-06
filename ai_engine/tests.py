import json
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from patients.models import PatientProfile, CaregiverPatientRelationship
from games.models import Game, GameSession
from ai_engine.models import DifficultyRecommendation, Alert
from ai_engine.services.adaptive_difficulty import (
    evaluate_adaptive_difficulty,
    process_session_adaptive_difficulty,
    sanitize_session_data,
    WINDOW_SIZE
)

User = get_user_model()


class AdaptiveDifficultyServiceUnitTests(TestCase):
    """
    Unit tests evaluating rule-based adaptive difficulty logic independently of Django views:
    - High-performance scenarios (promotion).
    - Low-performance scenarios (demotion to restore comfort).
    - Increasing mistake trends (fatigue prevention).
    - Inconsistent scores (maintaining stability).
    - Insufficient history (baseline gathering).
    - Minimum and maximum boundary constraints.
    - Sanitization of corrupted/invalid values.
    - Explainability verification.
    """

    def test_insufficient_history_maintains_difficulty(self):
        """Rule 1: Fewer than WINDOW_SIZE sessions must maintain current level."""
        # 0 sessions
        res0 = evaluate_adaptive_difficulty(current_difficulty='EASY', recent_sessions=[])
        self.assertEqual(res0.decision, DifficultyRecommendation.Decision.MAINTAIN)
        self.assertEqual(res0.reason_code, DifficultyRecommendation.ReasonCode.INSUFFICIENT_HISTORY)
        self.assertEqual(res0.recommended_difficulty, 'EASY')
        self.assertIn('gentle baseline', res0.explanation)

        # 1 session (even with 100%)
        res1 = evaluate_adaptive_difficulty(
            current_difficulty='EASY',
            recent_sessions=[{'score': 100, 'max_score': 100, 'mistakes_count': 0}]
        )
        self.assertEqual(res1.decision, DifficultyRecommendation.Decision.MAINTAIN)
        self.assertEqual(res1.reason_code, DifficultyRecommendation.ReasonCode.INSUFFICIENT_HISTORY)

        # 2 sessions
        res2 = evaluate_adaptive_difficulty(
            current_difficulty='MEDIUM',
            recent_sessions=[
                {'score': 95, 'max_score': 100, 'mistakes_count': 0},
                {'score': 95, 'max_score': 100, 'mistakes_count': 1}
            ]
        )
        self.assertEqual(res2.decision, DifficultyRecommendation.Decision.MAINTAIN)
        self.assertEqual(res2.recommended_difficulty, 'MEDIUM')

    def test_high_performance_increases_difficulty(self):
        """Rule 2: Sustained high mastery (avg >= 90%, min >= 85%, mistakes <= 1.0) advances difficulty."""
        # EASY -> MEDIUM
        sessions_easy = [
            {'score': 95, 'max_score': 100, 'mistakes_count': 0, 'time_taken_seconds': 30},
            {'score': 90, 'max_score': 100, 'mistakes_count': 1, 'time_taken_seconds': 35},
            {'score': 100, 'max_score': 100, 'mistakes_count': 0, 'time_taken_seconds': 28},
        ]
        res_easy = evaluate_adaptive_difficulty(current_difficulty='EASY', recent_sessions=sessions_easy)
        self.assertEqual(res_easy.decision, DifficultyRecommendation.Decision.INCREASE)
        self.assertEqual(res_easy.recommended_difficulty, 'MEDIUM')
        self.assertEqual(res_easy.reason_code, DifficultyRecommendation.ReasonCode.CONSISTENT_HIGH_MASTERY)
        self.assertIn('stepping up to MEDIUM', res_easy.explanation)

        # MEDIUM -> HARD
        sessions_medium = [
            {'score': 95, 'max_score': 100, 'mistakes_count': 0, 'time_taken_seconds': 45},
            {'score': 95, 'max_score': 100, 'mistakes_count': 1, 'time_taken_seconds': 40},
            {'score': 90, 'max_score': 100, 'mistakes_count': 0, 'time_taken_seconds': 50},
        ]
        res_med = evaluate_adaptive_difficulty(current_difficulty='MEDIUM', recent_sessions=sessions_medium)
        self.assertEqual(res_med.decision, DifficultyRecommendation.Decision.INCREASE)
        self.assertEqual(res_med.recommended_difficulty, 'HARD')

    def test_high_performance_max_difficulty_boundary(self):
        """Rule 2 Boundary: When already at HARD, high mastery maintains HARD."""
        sessions_hard = [
            {'score': 95, 'max_score': 100, 'mistakes_count': 0},
            {'score': 100, 'max_score': 100, 'mistakes_count': 0},
            {'score': 95, 'max_score': 100, 'mistakes_count': 1},
        ]
        res_hard = evaluate_adaptive_difficulty(current_difficulty='HARD', recent_sessions=sessions_hard)
        self.assertEqual(res_hard.decision, DifficultyRecommendation.Decision.MAINTAIN)
        self.assertEqual(res_hard.recommended_difficulty, 'HARD')
        self.assertEqual(res_hard.reason_code, DifficultyRecommendation.ReasonCode.MAX_DIFFICULTY_REACHED)
        self.assertIn('highest difficulty level', res_hard.explanation)

    def test_low_performance_decreases_difficulty(self):
        """Rule 3: Repeated low scores (avg <= 65% or >=2 scores <= 60%) eases difficulty to restore comfort."""
        # HARD -> MEDIUM
        sessions_hard = [
            {'score': 55, 'max_score': 100, 'mistakes_count': 4},
            {'score': 60, 'max_score': 100, 'mistakes_count': 3},
            {'score': 50, 'max_score': 100, 'mistakes_count': 5},
        ]
        res_hard = evaluate_adaptive_difficulty(current_difficulty='HARD', recent_sessions=sessions_hard)
        self.assertEqual(res_hard.decision, DifficultyRecommendation.Decision.DECREASE)
        self.assertEqual(res_hard.recommended_difficulty, 'MEDIUM')
        self.assertEqual(res_hard.reason_code, DifficultyRecommendation.ReasonCode.SUSTAINED_CHALLENGE)
        self.assertIn('Easing difficulty to MEDIUM', res_hard.explanation)
        self.assertIn('not a medical assessment', res_hard.explanation)

        # MEDIUM -> EASY
        sessions_med = [
            {'score': 60, 'max_score': 100, 'mistakes_count': 3},
            {'score': 65, 'max_score': 100, 'mistakes_count': 4},
            {'score': 55, 'max_score': 100, 'mistakes_count': 3},
        ]
        res_med = evaluate_adaptive_difficulty(current_difficulty='MEDIUM', recent_sessions=sessions_med)
        self.assertEqual(res_med.decision, DifficultyRecommendation.Decision.DECREASE)
        self.assertEqual(res_med.recommended_difficulty, 'EASY')

    def test_low_performance_min_difficulty_boundary(self):
        """Rule 3 Boundary: When already at EASY, low scores maintain EASY without negative clinical framing."""
        sessions_easy = [
            {'score': 55, 'max_score': 100, 'mistakes_count': 3},
            {'score': 50, 'max_score': 100, 'mistakes_count': 4},
            {'score': 60, 'max_score': 100, 'mistakes_count': 3},
        ]
        res = evaluate_adaptive_difficulty(current_difficulty='EASY', recent_sessions=sessions_easy)
        self.assertEqual(res.decision, DifficultyRecommendation.Decision.MAINTAIN)
        self.assertEqual(res.recommended_difficulty, 'EASY')
        self.assertEqual(res.reason_code, DifficultyRecommendation.ReasonCode.MIN_DIFFICULTY_REACHED)
        self.assertIn('Maintaining Gentle', res.explanation)

    def test_increasing_mistakes_triggers_decrease(self):
        """Rule 4: Strictly increasing mistakes (e.g. 1 -> 3 -> 5) eases difficulty to prevent fatigue."""
        # Note: recent_sessions is newest-first: [newest, middle, oldest]
        sessions_fatigue = [
            {'score': 70, 'max_score': 100, 'mistakes_count': 6},  # Newest
            {'score': 75, 'max_score': 100, 'mistakes_count': 3},  # Middle
            {'score': 80, 'max_score': 100, 'mistakes_count': 1},  # Oldest
        ]
        res = evaluate_adaptive_difficulty(current_difficulty='MEDIUM', recent_sessions=sessions_fatigue)
        self.assertEqual(res.decision, DifficultyRecommendation.Decision.DECREASE)
        self.assertEqual(res.recommended_difficulty, 'EASY')
        self.assertEqual(res.reason_code, DifficultyRecommendation.ReasonCode.RISING_MISTAKES)
        self.assertIn('rising hesitation and mistakes', res.explanation)

    def test_inconsistent_scores_maintains_current_difficulty(self):
        """Rule 5: Normal day-to-day variance maintains current difficulty without oscillation."""
        sessions_inconsistent = [
            {'score': 95, 'max_score': 100, 'mistakes_count': 1},  # High
            {'score': 70, 'max_score': 100, 'mistakes_count': 2},  # Moderate
            {'score': 85, 'max_score': 100, 'mistakes_count': 1},  # Good
        ]
        # Average = 83.3% (between 65% and 90%), mistakes steady -> maintain
        res = evaluate_adaptive_difficulty(current_difficulty='MEDIUM', recent_sessions=sessions_inconsistent)
        self.assertEqual(res.decision, DifficultyRecommendation.Decision.MAINTAIN)
        self.assertEqual(res.recommended_difficulty, 'MEDIUM')
        self.assertEqual(res.reason_code, DifficultyRecommendation.ReasonCode.INCONSISTENT_PERFORMANCE)
        self.assertIn('normal day-to-day variance', res.explanation)

    def test_single_unreliable_result_does_not_change_difficulty(self):
        """Tests that a single bad score in an otherwise strong window does not prematurely demote."""
        sessions = [
            {'score': 55, 'max_score': 100, 'mistakes_count': 3},  # One off-day
            {'score': 95, 'max_score': 100, 'mistakes_count': 0},
            {'score': 95, 'max_score': 100, 'mistakes_count': 0},
        ]
        # Average is 81.7%, only 1 low score -> maintains level
        res = evaluate_adaptive_difficulty(current_difficulty='MEDIUM', recent_sessions=sessions)
        self.assertEqual(res.decision, DifficultyRecommendation.Decision.MAINTAIN)
        self.assertEqual(res.recommended_difficulty, 'MEDIUM')

    def test_invalid_session_values_filtered_out(self):
        """Tests that negative numbers, corrupted values, and impossible scores are cleanly filtered."""
        corrupted_sessions = [
            {'score': -20, 'max_score': 100, 'mistakes_count': 0},      # Invalid negative score
            {'score': 150, 'max_score': 100, 'mistakes_count': 0},      # Exceeds max score
            {'score': 90, 'max_score': 100, 'mistakes_count': -5},      # Negative mistakes
            {'score': 'bad', 'max_score': 100, 'mistakes_count': 0},     # Non-numeric
            {'score': 95, 'max_score': 100, 'mistakes_count': 0},       # Valid 1
            {'score': 90, 'max_score': 100, 'mistakes_count': 1},       # Valid 2
        ]
        cleaned = sanitize_session_data(corrupted_sessions)
        self.assertEqual(len(cleaned), 2)
        # Because only 2 valid sessions remain, evaluated as insufficient history
        res = evaluate_adaptive_difficulty(current_difficulty='EASY', recent_sessions=corrupted_sessions)
        self.assertEqual(res.decision, DifficultyRecommendation.Decision.MAINTAIN)
        self.assertEqual(res.reason_code, DifficultyRecommendation.ReasonCode.INSUFFICIENT_HISTORY)


class AdaptiveDifficultyIntegrationTests(TestCase):
    """
    Integration tests with database models:
    - Session saving and difficulty recommendation persistence
    - Patient isolation (different patients with different trajectories)
    - GameSession API integration and telemetry response
    """

    def setUp(self):
        self.client = Client()

        # Patient 1: High performer
        self.pt_user_1 = User.objects.create_user(username='pt_expert', password='pw', role=User.Role.PATIENT)
        self.patient_1 = PatientProfile.objects.create(
            user=self.pt_user_1, age=70, emergency_contact_name='A', emergency_contact_number='1'
        )

        # Patient 2: Needs gentle support
        self.pt_user_2 = User.objects.create_user(username='pt_gentle', password='pw', role=User.Role.PATIENT)
        self.patient_2 = PatientProfile.objects.create(
            user=self.pt_user_2, age=82, emergency_contact_name='B', emergency_contact_number='2'
        )

        # Games
        self.game = Game.objects.create(
            title='Assam Cultural Match',
            slug='assam-cultural-match',
            difficulty_level=Game.Difficulty.EASY,
            is_active=True
        )

    def test_process_session_adaptive_difficulty_persists_model(self):
        """Tests that process_session_adaptive_difficulty evaluates and persists DifficultyRecommendation."""
        now = timezone.now()

        # Seed 3 high-scoring sessions for Patient 1
        for i in range(3):
            GameSession.objects.create(
                patient=self.patient_1,
                game=self.game,
                score=95,
                max_score=100,
                mistakes_count=0,
                difficulty_level='EASY',
                session_date=now - timedelta(hours=3 - i)
            )

        latest_session = GameSession.objects.filter(patient=self.patient_1).latest('session_date')
        recommendation = process_session_adaptive_difficulty(latest_session)

        self.assertIsInstance(recommendation, DifficultyRecommendation)
        self.assertEqual(recommendation.patient, self.patient_1)
        self.assertEqual(recommendation.game, self.game)
        self.assertEqual(recommendation.current_difficulty, 'EASY')
        self.assertEqual(recommendation.recommended_difficulty, 'MEDIUM')
        self.assertEqual(recommendation.decision, DifficultyRecommendation.Decision.INCREASE)
        self.assertEqual(DifficultyRecommendation.objects.filter(patient=self.patient_1).count(), 1)

    def test_different_patients_isolated_histories(self):
        """Tests that Patient 1's high performance does NOT affect Patient 2's adaptive recommendation."""
        now = timezone.now()

        # Patient 1 gets 3 expert sessions -> Promoted to MEDIUM
        for i in range(3):
            GameSession.objects.create(
                patient=self.patient_1,
                game=self.game,
                score=100,
                max_score=100,
                mistakes_count=0,
                difficulty_level='EASY',
                session_date=now - timedelta(hours=5 - i)
            )
        rec1 = process_session_adaptive_difficulty(GameSession.objects.filter(patient=self.patient_1).first())
        self.assertEqual(rec1.recommended_difficulty, 'MEDIUM')

        # Patient 2 only has 1 session -> Maintained at EASY (INSUFFICIENT_HISTORY)
        session_pt2 = GameSession.objects.create(
            patient=self.patient_2,
            game=self.game,
            score=60,
            max_score=100,
            mistakes_count=3,
            difficulty_level='EASY',
            session_date=now
        )
        rec2 = process_session_adaptive_difficulty(session_pt2)
        self.assertEqual(rec2.recommended_difficulty, 'EASY')
        self.assertEqual(rec2.reason_code, DifficultyRecommendation.ReasonCode.INSUFFICIENT_HISTORY)

    def test_game_session_api_triggers_adaptive_difficulty(self):
        """Tests that submitting a session via /games/api/save-session/ triggers adaptive difficulty."""
        self.client.force_login(self.pt_user_1)

        payload = {
            'game_id': self.game.id,
            'score': 95,
            'max_score': 100,
            'time_taken_seconds': 40,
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
        self.assertIn('recommended_difficulty', data)
        self.assertIn('adaptive_decision', data)
        self.assertIn('adaptive_explanation', data)
        # Recommendation was persisted
        self.assertTrue(DifficultyRecommendation.objects.filter(patient=self.patient_1, game=self.game).exists())


class CaregiverAdaptiveInsightsViewTests(TestCase):
    """
    Tests caregiver viewing explainable adaptive difficulty insights:
    - Authorization & display
    - Cross-caregiver security & isolation
    - Safety disclaimer verification
    - JSON recommendation API endpoint
    """

    def setUp(self):
        self.client = Client()
        self.caregiver_a = User.objects.create_user(username='cg_ai_a', password='pw', role=User.Role.CAREGIVER)
        self.caregiver_b = User.objects.create_user(username='cg_ai_b', password='pw', role=User.Role.CAREGIVER)

        self.patient_user_a = User.objects.create_user(username='pt_ai_a', password='pw', role=User.Role.PATIENT)
        self.patient_a = PatientProfile.objects.create(
            user=self.patient_user_a, age=75, emergency_contact_name='X', emergency_contact_number='1'
        )
        CaregiverPatientRelationship.objects.create(caregiver=self.caregiver_a, patient=self.patient_a)

        self.game = Game.objects.create(title='Word Recall', slug='word-recall', is_active=True)

        self.rec = DifficultyRecommendation.objects.create(
            patient=self.patient_a,
            game=self.game,
            current_difficulty='EASY',
            recommended_difficulty='MEDIUM',
            decision=DifficultyRecommendation.Decision.INCREASE,
            reason_code=DifficultyRecommendation.ReasonCode.CONSISTENT_HIGH_MASTERY,
            explanation='Sustained mastery with 95% average score. Stepping up to MEDIUM for fresh engagement.'
        )

    def test_caregiver_can_view_patient_adaptive_insights(self):
        """Tests that authorized caregiver can view the explainable recommendations log."""
        self.client.force_login(self.caregiver_a)
        response = self.client.get(reverse('ai_engine:patient_insights', kwargs={'patient_id': self.patient_a.id}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Adaptive Difficulty & Personalization Insights')
        self.assertContains(response, 'Clinical Safety & Engagement Notice')
        self.assertContains(response, 'Word Recall')
        self.assertContains(response, 'Sustained mastery with 95% average score')
        self.assertContains(response, 'Increase Challenge')

    def test_cross_caregiver_isolation_in_adaptive_insights(self):
        """Security: Caregiver B cannot view Patient A's adaptive recommendations (HTTP 404)."""
        self.client.force_login(self.caregiver_b)
        response = self.client.get(reverse('ai_engine:patient_insights', kwargs={'patient_id': self.patient_a.id}))
        self.assertEqual(response.status_code, 404)

    def test_patient_role_redirected_from_adaptive_insights(self):
        """Patients are blocked from caregiver insight logs and redirected to their personal dashboard."""
        self.client.force_login(self.patient_user_a)
        response = self.client.get(reverse('ai_engine:insights'))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('accounts:dashboard_redirect'), target_status_code=302)

    def test_adaptive_recommendation_api_success(self):
        """Tests the JSON API endpoint for querying recommendations."""
        self.client.force_login(self.caregiver_a)
        response = self.client.get(
            reverse('ai_engine:api_recommendation') + f"?patient_id={self.patient_a.id}&game_id={self.game.id}"
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['status'], 'success')
        self.assertEqual(data['recommended_difficulty'], 'MEDIUM')
        self.assertEqual(data['decision'], 'INCREASE')
        self.assertIn('Sustained mastery', data['explanation'])


class PatientTrendAnalysisTests(TestCase):
    """
    Tests patient performance analysis against personal baseline:
    - Personal baseline calculation
    - Trend comparison against historical window
    - Sudden performance drops
    - Increasing mistake detection
    - Engagement drop detection
    - OLS linear regression slope calculation
    - Self-comparison isolation (no cross-patient contamination)
    """

    def setUp(self):
        self.caregiver = User.objects.create_user(username='cg_trend', password='pw', role=User.Role.CAREGIVER)
        self.pt_user_1 = User.objects.create_user(username='pt_trend_1', password='pw', role=User.Role.PATIENT)
        self.patient_1 = PatientProfile.objects.create(
            user=self.pt_user_1, age=73, emergency_contact_name='A', emergency_contact_number='1'
        )
        CaregiverPatientRelationship.objects.create(caregiver=self.caregiver, patient=self.patient_1)

        self.pt_user_2 = User.objects.create_user(username='pt_trend_2', password='pw', role=User.Role.PATIENT)
        self.patient_2 = PatientProfile.objects.create(
            user=self.pt_user_2, age=80, emergency_contact_name='B', emergency_contact_number='2'
        )
        CaregiverPatientRelationship.objects.create(caregiver=self.caregiver, patient=self.patient_2)

        self.game = Game.objects.create(title='Assam Match', slug='assam-match', is_active=True)

    def test_baseline_calculation_with_known_data(self):
        """Tests calculation of baseline average score, mistakes, time, and session frequency."""
        from ai_engine.services.trend_analysis import calculate_patient_baseline

        now = timezone.now()
        # Seed 4 historical sessions (15 to 25 days ago)
        # Scores: 90, 95, 85, 90 -> avg = 90.0
        # Mistakes: 1, 0, 2, 1 -> avg = 1.0
        # Times: 40, 50, 45, 45 -> avg = 45.0
        days_ago = [15, 18, 22, 25]
        scores = [90, 95, 85, 90]
        mistakes = [1, 0, 2, 1]
        times = [40, 50, 45, 45]

        for d, s, m, t in zip(days_ago, scores, mistakes, times):
            GameSession.objects.create(
                patient=self.patient_1,
                game=self.game,
                score=s,
                max_score=100,
                mistakes_count=m,
                time_taken_seconds=t,
                session_date=now - timedelta(days=d)
            )

        baseline = calculate_patient_baseline(self.patient_1)
        self.assertTrue(baseline['has_sufficient_data'])
        self.assertEqual(baseline['sessions_count'], 4)
        self.assertEqual(baseline['baseline_avg_score'], 90.0)
        self.assertEqual(baseline['baseline_avg_mistakes'], 1.0)
        self.assertEqual(baseline['baseline_avg_time'], 45.0)

    def test_insufficient_historical_data(self):
        """Tests that patients with < 3 baseline sessions are marked with insufficient data."""
        from ai_engine.services.trend_analysis import calculate_patient_baseline, analyze_patient_performance_trend

        # Patient 2 has only 1 session
        GameSession.objects.create(
            patient=self.patient_2,
            game=self.game,
            score=80,
            session_date=timezone.now() - timedelta(days=15)
        )
        baseline = calculate_patient_baseline(self.patient_2)
        self.assertFalse(baseline['has_sufficient_data'])

        trend = analyze_patient_performance_trend(self.patient_2)
        self.assertEqual(trend['status'], 'INSUFFICIENT_DATA')
        self.assertIn('baseline is still forming', trend['explanation'])

    def test_sudden_performance_drop_detection(self):
        """Tests that a drop >= 20% compared to personal baseline triggers NEEDS_ATTENTION."""
        from ai_engine.services.trend_analysis import analyze_patient_performance_trend

        now = timezone.now()
        # Historical baseline: 3 sessions with avg score 95%
        for i in range(3):
            GameSession.objects.create(
                patient=self.patient_1,
                game=self.game,
                score=95,
                session_date=now - timedelta(days=12 + i)
            )

        # Recent sessions (last 3 days): avg score 60% (drop of 35 points / 36.8%)
        for i in range(2):
            GameSession.objects.create(
                patient=self.patient_1,
                game=self.game,
                score=60,
                session_date=now - timedelta(days=1 + i)
            )

        trend = analyze_patient_performance_trend(self.patient_1)
        self.assertEqual(trend['status'], 'NEEDS_ATTENTION')
        self.assertTrue(trend['has_significant_score_drop'])
        self.assertLessEqual(trend['score_change_pct'], -20.0)
        self.assertIn('Recent trend differs from personal baseline', trend['explanation'])

    def test_increasing_mistakes_trend_detection(self):
        """Tests that mistakes doubling personal baseline triggers NEEDS_ATTENTION."""
        from ai_engine.services.trend_analysis import analyze_patient_performance_trend

        now = timezone.now()
        # Historical baseline: 3 sessions with avg mistakes = 1.0
        for i in range(3):
            GameSession.objects.create(
                patient=self.patient_1,
                game=self.game,
                score=90,
                mistakes_count=1,
                session_date=now - timedelta(days=12 + i)
            )

        # Recent sessions: mistakes = 4, 5 (avg = 4.5, factor > 2.0)
        GameSession.objects.create(patient=self.patient_1, game=self.game, score=75, mistakes_count=4, session_date=now - timedelta(days=2))
        GameSession.objects.create(patient=self.patient_1, game=self.game, score=70, mistakes_count=5, session_date=now - timedelta(days=1))

        trend = analyze_patient_performance_trend(self.patient_1)
        self.assertEqual(trend['status'], 'NEEDS_ATTENTION')
        self.assertTrue(trend['has_rising_mistakes'])

    def test_engagement_drop_detection(self):
        """Tests that an active patient stopping play for 4+ days triggers engagement drop."""
        from ai_engine.services.trend_analysis import analyze_patient_performance_trend

        now = timezone.now()
        # Historical baseline: 6 sessions (high weekly engagement)
        for i in range(6):
            GameSession.objects.create(
                patient=self.patient_1,
                game=self.game,
                score=90,
                session_date=now - timedelta(days=10 + i * 2)
            )

        # No sessions in last 6 days
        trend = analyze_patient_performance_trend(self.patient_1)
        self.assertTrue(trend['has_engagement_drop'])
        self.assertEqual(trend['status'], 'NEEDS_ATTENTION')

    def test_linear_regression_slope_calculation(self):
        """Tests OLS linear regression trend-line calculation."""
        from ai_engine.services.ml_analysis import compute_longitudinal_trend_line

        # Upward trajectory: 70, 75, 80, 85, 90 (slope = +5.0)
        up_res = compute_longitudinal_trend_line([70, 75, 80, 85, 90])
        self.assertTrue(up_res['is_valid'])
        self.assertEqual(up_res['slope'], 5.0)
        self.assertEqual(up_res['trend'], 'POSITIVE_TRAJECTORY')

        # Stable trajectory: 80, 81, 79, 80, 80
        stable_res = compute_longitudinal_trend_line([80, 81, 79, 80, 80])
        self.assertTrue(stable_res['is_valid'])
        self.assertEqual(stable_res['trend'], 'STABLE_CONSISTENCY')

        # Descending trajectory: 90, 85, 80, 75
        down_res = compute_longitudinal_trend_line([90, 85, 80, 75])
        self.assertTrue(down_res['is_valid'])
        self.assertEqual(down_res['trend'], 'ATTENTION_SUGGESTED')


class CaregiverAlertsTests(TestCase):
    """
    Tests Caregiver Alert generation and actions:
    - Missed medication alerts
    - Repeated missed routines alerts
    - Duplicate alert prevention
    - Mark read and resolve workflows
    - Cross-caregiver access restrictions
    """

    def setUp(self):
        self.client = Client()

        self.caregiver_a = User.objects.create_user(username='cg_alert_a', password='pw', role=User.Role.CAREGIVER)
        self.caregiver_b = User.objects.create_user(username='cg_alert_b', password='pw', role=User.Role.CAREGIVER)

        self.pt_user_a = User.objects.create_user(username='pt_alert_a', password='pw', role=User.Role.PATIENT)
        self.patient_a = PatientProfile.objects.create(
            user=self.pt_user_a, age=76, emergency_contact_name='X', emergency_contact_number='1'
        )
        CaregiverPatientRelationship.objects.create(caregiver=self.caregiver_a, patient=self.patient_a)

    def test_missed_medication_alert_generation(self):
        """Tests that a missed medication reminder generates a CRITICAL alert."""
        from ai_engine.services.alerts import evaluate_and_generate_alerts
        from reminders.models import Reminder

        Reminder.objects.create(
            patient=self.patient_a,
            title="Blood Pressure Tablet",
            category=Reminder.Category.MEDICATION,
            status=Reminder.Status.MISSED,
            reminder_datetime=timezone.now() - timedelta(hours=2),
            created_by=self.caregiver_a
        )

        alerts = evaluate_and_generate_alerts(self.patient_a)
        self.assertEqual(len(alerts), 1)
        med_alert = alerts[0]
        self.assertEqual(med_alert.alert_type, Alert.AlertType.MISSED_MEDICATION)
        self.assertEqual(med_alert.severity, Alert.Severity.CRITICAL)
        self.assertIn("Blood Pressure Tablet", med_alert.title)

    def test_repeated_missed_routines_alert(self):
        """Tests that >= 2 missed routines generate a WARNING alert."""
        from ai_engine.services.alerts import evaluate_and_generate_alerts
        from reminders.models import Reminder

        now = timezone.now()
        for i in range(2):
            Reminder.objects.create(
                patient=self.patient_a,
                title=f"Evening Walk {i}",
                category=Reminder.Category.ROUTINE,
                status=Reminder.Status.MISSED,
                reminder_datetime=now - timedelta(days=i + 1),
                created_by=self.caregiver_a
            )

        alerts = evaluate_and_generate_alerts(self.patient_a)
        routine_alerts = [a for a in alerts if a.alert_type == Alert.AlertType.REPEATED_MISSED_ROUTINES]
        self.assertEqual(len(routine_alerts), 1)
        self.assertEqual(routine_alerts[0].severity, Alert.Severity.WARNING)

    def test_duplicate_alert_prevention(self):
        """Tests that calling alert evaluation repeatedly does not create duplicate alert records."""
        from ai_engine.services.alerts import evaluate_and_generate_alerts
        from reminders.models import Reminder

        Reminder.objects.create(
            patient=self.patient_a,
            title="Morning Insulin",
            category=Reminder.Category.MEDICATION,
            status=Reminder.Status.MISSED,
            reminder_datetime=timezone.now() - timedelta(hours=1),
            created_by=self.caregiver_a
        )

        # First run generates 1 alert
        alerts1 = evaluate_and_generate_alerts(self.patient_a)
        self.assertEqual(len(alerts1), 1)
        count1 = Alert.objects.filter(patient=self.patient_a, alert_type=Alert.AlertType.MISSED_MEDICATION).count()
        self.assertEqual(count1, 1)

        # Second run immediately after
        alerts2 = evaluate_and_generate_alerts(self.patient_a)
        count2 = Alert.objects.filter(patient=self.patient_a, alert_type=Alert.AlertType.MISSED_MEDICATION).count()
        # Must still be exactly 1!
        self.assertEqual(count2, 1)

    def test_mark_alert_read_and_resolved(self):
        """Tests caregiver actions to mark alert as read and resolve."""
        alert = Alert.objects.create(
            patient=self.patient_a,
            alert_type=Alert.AlertType.GENERAL,
            title="General Notice",
            description="Notice text",
            severity=Alert.Severity.INFO
        )
        self.client.force_login(self.caregiver_a)

        # Mark read
        res_read = self.client.post(reverse('ai_engine:mark_alert_read', kwargs={'alert_id': alert.id}))
        self.assertEqual(res_read.status_code, 200)
        alert.refresh_from_db()
        self.assertTrue(alert.is_read)

        # Resolve
        res_resolve = self.client.post(reverse('ai_engine:resolve_alert', kwargs={'alert_id': alert.id}))
        self.assertEqual(res_resolve.status_code, 200)
        alert.refresh_from_db()
        self.assertTrue(alert.is_resolved)
        self.assertIsNotNone(alert.resolved_at)

    def test_caregiver_access_restrictions_on_alerts(self):
        """Security: Caregiver B cannot mark read or resolve Caregiver A's patient alerts (HTTP 404)."""
        alert = Alert.objects.create(
            patient=self.patient_a,
            alert_type=Alert.AlertType.MISSED_MEDICATION,
            title="Private Alert",
            description="Private"
        )
        self.client.force_login(self.caregiver_b)

        res_read = self.client.post(reverse('ai_engine:mark_alert_read', kwargs={'alert_id': alert.id}))
        self.assertEqual(res_read.status_code, 404)

        res_resolve = self.client.post(reverse('ai_engine:resolve_alert', kwargs={'alert_id': alert.id}))
        self.assertEqual(res_resolve.status_code, 404)


class GameRecommendationsTests(TestCase):
    """
    Tests explainable game recommendation logic:
    - Patient interest matching
    - Preferred language affinity
    - Historical engagement and category balancing
    - Calibrated difficulty reflection
    """

    def setUp(self):
        self.user = User.objects.create_user(username='pt_rec', password='pw', role=User.Role.PATIENT)
        self.patient = PatientProfile.objects.create(
            user=self.user,
            age=74,
            preferred_language='Assamese (অসমীয়া)',
            interests_and_hobbies='Assam tea gardens, folk music, Bihu celebrations, weaving',
            emergency_contact_name='Bikash',
            emergency_contact_number='123'
        )

        self.game_assam = Game.objects.create(
            title='Assam Cultural Match',
            slug='assam-cultural-match',
            category=Game.Category.MEMORY,
            description='Match pairs of familiar Assamese cultural objects like Tea, Gamosa, and Bihu Dhol.',
            difficulty_level=Game.Difficulty.EASY,
            is_active=True
        )
        self.game_words = Game.objects.create(
            title='Word & Object Recognition',
            slug='word-object-recall',
            category=Game.Category.RECALL,
            description='Identify familiar objects in Assamese or English.',
            difficulty_level=Game.Difficulty.EASY,
            is_active=True
        )
        self.game_patterns = Game.objects.create(
            title='Pattern Recognition',
            slug='pattern-recognition',
            category=Game.Category.PATTERN,
            description='Observe sequences of festive colors and shapes.',
            difficulty_level=Game.Difficulty.EASY,
            is_active=True
        )

    def test_recommendations_with_patient_interests(self):
        """Tests that game matching patient interests (tea, bihu) receives high score and explicit reasons."""
        from ai_engine.services.recommendations import get_personalized_game_recommendations

        recommendations = get_personalized_game_recommendations(self.patient, limit=3)
        self.assertEqual(len(recommendations), 3)

        top_rec = recommendations[0]
        # Assam Cultural Match matches tea, bihu, music, weaving
        self.assertEqual(top_rec['game'], self.game_assam)
        self.assertGreater(top_rec['match_score'], 70.0)

        # Check explainable reasons
        reasons_text = " ".join(top_rec['reasons'])
        self.assertIn("Connects with your interests", reasons_text)

    def test_recommendations_preferred_language_affinity(self):
        """Tests that preferred language (Assamese) provides affinity bonus to localized games."""
        from ai_engine.services.recommendations import get_personalized_game_recommendations

        recommendations = get_personalized_game_recommendations(self.patient)
        for rec in recommendations:
            if rec['game'].slug in ['word-object-recall', 'assam-cultural-match']:
                reasons_text = " ".join(rec['reasons'])
                self.assertIn("Assamese", reasons_text)

    def test_recommendations_reflects_calibrated_difficulty(self):
        """Tests that recent DifficultyRecommendation updates the recommended difficulty in game cards."""
        from ai_engine.services.recommendations import get_personalized_game_recommendations

        # Suppose patient calibrated to MEDIUM for Assam Match
        DifficultyRecommendation.objects.create(
            patient=self.patient,
            game=self.game_assam,
            current_difficulty='EASY',
            recommended_difficulty='MEDIUM',
            decision='INCREASE',
            reason_code='CONSISTENT_HIGH_MASTERY',
            explanation='High mastery'
        )

        recommendations = get_personalized_game_recommendations(self.patient)
        assam_rec = next(r for r in recommendations if r['game'] == self.game_assam)
        self.assertEqual(assam_rec['recommended_difficulty'], 'MEDIUM')
        reasons_text = " ".join(assam_rec['reasons'])
        self.assertIn("Moderate", reasons_text)

