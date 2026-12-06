"""
Explainable, Rule-Based Game Recommendation Service.
Recommends cognitive activities personalized to each patient based on:
1. Patient interests and hobbies.
2. Preferred language.
3. Historical game engagement.
4. Recent calibrated difficulty level.
5. Balanced cognitive categories.
"""

from games.models import Game, GameSession
from ai_engine.models import DifficultyRecommendation


INTEREST_KEYWORD_MAP = {
    'tea': ['assam-cultural-match', 'word-object-recall'],
    'garden': ['assam-cultural-match', 'word-object-recall'],
    'bihu': ['assam-cultural-match', 'pattern-recognition'],
    'music': ['assam-cultural-match', 'pattern-recognition'],
    'culture': ['assam-cultural-match', 'word-object-recall', 'pattern-recognition'],
    'nature': ['assam-cultural-match', 'word-object-recall', 'pattern-recognition'],
    'rhino': ['assam-cultural-match', 'word-object-recall'],
    'family': ['who-is-this'],
    'photos': ['who-is-this'],
    'reminiscence': ['who-is-this', 'word-object-recall'],
    'routine': ['daily-orientation'],
    'calendar': ['daily-orientation'],
    'shapes': ['pattern-recognition'],
    'colors': ['pattern-recognition'],
    'puzzles': ['pattern-recognition', 'assam-cultural-match'],
}


def get_personalized_game_recommendations(patient, limit=3):
    """
    Computes transparent, rule-scored game recommendations for a patient.
    """
    games = list(Game.objects.filter(is_active=True))
    if not games:
        return []

    # 1. Parse Patient Interests
    raw_interests = getattr(patient, 'interests_and_hobbies', '') or ''
    interest_words = [w.strip().lower() for w in raw_interests.replace(',', ' ').split() if len(w) > 3]

    # 2. Preferred Language
    pref_lang = getattr(patient, 'preferred_language', 'English')

    # 3. Previous Engagement Profile
    sessions = GameSession.objects.filter(
        patient=patient,
        completion_status=GameSession.CompletionStatus.COMPLETED
    )
    played_counts = {}
    for s in sessions:
        played_counts[s.game_id] = played_counts.get(s.game_id, 0) + 1

    # 4. Recent Calibrated Difficulties
    latest_recommendations = {}
    for rec in DifficultyRecommendation.objects.filter(patient=patient).order_by('created_at'):
        latest_recommendations[rec.game_id] = rec.recommended_difficulty

    scored_games = []

    for game in games:
        score = 50.0  # Base compatibility score
        reasons = []

        # Interest keyword matching
        matched_interests = []
        for kw in interest_words:
            matched_slugs = INTEREST_KEYWORD_MAP.get(kw, [])
            if game.slug in matched_slugs or kw in game.title.lower() or kw in game.description.lower():
                if kw not in matched_interests:
                    matched_interests.append(kw)

        if matched_interests:
            score += min(35.0, len(matched_interests) * 15.0)
            reasons.append(f"Connects with your interests in {', '.join(matched_interests[:2]).capitalize()}")

        # Language affinity
        if 'Assamese' in pref_lang and game.slug in ['word-object-recall', 'daily-orientation', 'assam-cultural-match']:
            score += 15.0
            reasons.append(f"Features rich Assamese language support")
        elif 'Hindi' in pref_lang and game.slug in ['word-object-recall', 'daily-orientation']:
            score += 15.0
            reasons.append(f"Features full Hindi language support")

        # Category balancing & engagement
        count = played_counts.get(game.id, 0)
        if count == 0:
            score += 10.0
            reasons.append(f"Fresh exercise to gently stimulate your {game.get_category_display()} skills")
        elif count >= 3:
            score += 8.0
            reasons.append(f"A familiar, comforting favorite ({count} enjoyable sessions played)")

        # Difficulty Personalization
        calibrated_diff = latest_recommendations.get(game.id, game.difficulty_level or 'EASY')
        if calibrated_diff == 'EASY':
            reasons.append("Calibrated to Gentle level for a relaxed, stress-free experience")
        elif calibrated_diff == 'MEDIUM':
            reasons.append("Calibrated to Moderate level for rewarding mental engagement")
        else:
            reasons.append("Calibrated to Challenging level for active cognitive stimulation")

        # Fallback explanation if few reasons
        if not reasons:
            reasons.append(f"Enjoyable cognitive activity designed for North Eastern families")

        scored_games.append({
            'game': game,
            'match_score': round(score, 1),
            'recommended_difficulty': calibrated_diff,
            'reasons': reasons[:4],
        })

    # Sort descending by match score
    scored_games.sort(key=lambda x: x['match_score'], reverse=True)
    return scored_games[:limit]
