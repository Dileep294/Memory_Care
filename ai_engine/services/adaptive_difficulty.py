"""
Explainable, Rule-Based Adaptive Difficulty Service.
Calculates cognitive activity level adjustments based on recent patient history.
Kept strictly outside Django views for clean testability and modularity.

Safety Notice:
This engine is exclusively for personalized engagement and comfort.
It is NOT a diagnostic tool. Low scores or difficulty reductions MUST NEVER
be interpreted as cognitive decline or medical deterioration.
"""

from dataclasses import dataclass
from typing import List, Optional, Dict, Any
from django.utils import timezone
from games.models import GameSession, Game
from ai_engine.models import DifficultyRecommendation


DIFFICULTY_LADDER = ['EASY', 'MEDIUM', 'HARD']
WINDOW_SIZE = 3

# High Mastery Thresholds
HIGH_MASTERY_AVG_SCORE = 90.0
HIGH_MASTERY_MIN_SCORE = 85.0
HIGH_MASTERY_MAX_MISTAKES = 1.0

# Sustained Challenge Thresholds
LOW_SCORE_AVG_THRESHOLD = 65.0
LOW_SCORE_SINGLE_THRESHOLD = 60.0
LOW_SCORE_COUNT_THRESHOLD = 2

# Mistake Trend Thresholds
MISTAKE_FATIGUE_THRESHOLD = 3.0
LATEST_MISTAKE_SPIKE = 4


@dataclass
class AdaptiveResult:
    current_difficulty: str
    recommended_difficulty: str
    decision: str
    reason_code: str
    explanation: str
    metrics: Dict[str, Any]


def sanitize_session_data(sessions) -> List[Dict[str, Any]]:
    """
    Extracts and validates raw session attributes, ignoring invalid or corrupted entries.
    Accepts GameSession model instances or dictionaries with score, max_score, mistakes_count, time_taken_seconds.
    """
    valid_data = []
    for s in sessions:
        if isinstance(s, dict):
            score = s.get('score', 0)
            max_score = s.get('max_score', 100)
            mistakes = s.get('mistakes_count', 0)
            time_taken = s.get('time_taken_seconds', 0)
            diff = s.get('difficulty_level', 'EASY')
            dt = s.get('session_date', timezone.now())
        else:
            score = getattr(s, 'score', 0)
            max_score = getattr(s, 'max_score', 100)
            mistakes = getattr(s, 'mistakes_count', 0)
            time_taken = getattr(s, 'time_taken_seconds', 0)
            diff = getattr(s, 'difficulty_level', 'EASY')
            dt = getattr(s, 'session_date', timezone.now())

        # Validate bounds
        try:
            score = int(score)
            max_score = int(max_score)
            mistakes = int(mistakes)
            time_taken = int(time_taken)
        except (ValueError, TypeError):
            continue

        if score < 0 or max_score <= 0 or score > max_score or mistakes < 0 or time_taken < 0:
            continue

        pct_score = round((score / max_score) * 100.0, 1) if max_score > 0 else 0.0

        valid_data.append({
            'score': score,
            'max_score': max_score,
            'pct_score': pct_score,
            'mistakes_count': mistakes,
            'time_taken_seconds': time_taken,
            'difficulty_level': diff.upper() if diff else 'EASY',
            'session_date': dt,
        })
    return valid_data


def evaluate_adaptive_difficulty(
    current_difficulty: str,
    recent_sessions: list,
    window_size: int = WINDOW_SIZE
) -> AdaptiveResult:
    """
    Pure-function business logic evaluating recent sessions against explainable rules.

    Rules applied in priority order:
    1. INSUFFICIENT_HISTORY: Less than window_size valid sessions -> MAINTAIN.
    2. CONSISTENT_HIGH_MASTERY: Sustained scores >=90%, min >=85%, mistakes <=1.0 -> INCREASE (or MAX reached).
    3. SUSTAINED_CHALLENGE: Avg score <=65% or >=2 scores <=60% -> DECREASE (or MIN reached).
    4. RISING_MISTAKES: Strictly increasing mistakes or recent spike -> DECREASE (or MIN reached).
    5. INCONSISTENT_PERFORMANCE: Normal variation within acceptable bounds -> MAINTAIN.
    """
    current_difficulty = current_difficulty.upper() if current_difficulty in DIFFICULTY_LADDER else 'EASY'
    valid_sessions = sanitize_session_data(recent_sessions)

    # We evaluate the most recent `window_size` sessions
    window = valid_sessions[:window_size]

    # Rule 1: Insufficient History
    if len(window) < window_size:
        return AdaptiveResult(
            current_difficulty=current_difficulty,
            recommended_difficulty=current_difficulty,
            decision=DifficultyRecommendation.Decision.MAINTAIN,
            reason_code=DifficultyRecommendation.ReasonCode.INSUFFICIENT_HISTORY,
            explanation=(
                f"Continuing at {current_difficulty} level to establish a steady, gentle baseline. "
                f"Evaluated {len(window)} of {window_size} required baseline sessions."
            ),
            metrics={
                'window_size': len(window),
                'required_window': window_size,
                'scores': [s['pct_score'] for s in window],
                'mistakes': [s['mistakes_count'] for s in window]
            }
        )

    # Compute Window Metrics
    scores = [s['pct_score'] for s in window]
    mistakes = [s['mistakes_count'] for s in window]
    times = [s['time_taken_seconds'] for s in window]

    avg_score = round(sum(scores) / len(scores), 1)
    min_score = min(scores)
    max_score_in_window = max(scores)
    avg_mistakes = round(sum(mistakes) / len(mistakes), 1)
    avg_time = round(sum(times) / len(times), 1)

    metrics = {
        'window_size': len(window),
        'avg_score': avg_score,
        'min_score': min_score,
        'max_score': max_score_in_window,
        'scores': scores,
        'avg_mistakes': avg_mistakes,
        'mistakes': mistakes,
        'avg_time_seconds': avg_time,
    }

    curr_idx = DIFFICULTY_LADDER.index(current_difficulty)

    # -------------------------------------------------------------
    # Rule 2: Consistently High Mastery
    # -------------------------------------------------------------
    if (avg_score >= HIGH_MASTERY_AVG_SCORE and
        min_score >= HIGH_MASTERY_MIN_SCORE and
        avg_mistakes <= HIGH_MASTERY_MAX_MISTAKES):

        if curr_idx < len(DIFFICULTY_LADDER) - 1:
            new_difficulty = DIFFICULTY_LADDER[curr_idx + 1]
            return AdaptiveResult(
                current_difficulty=current_difficulty,
                recommended_difficulty=new_difficulty,
                decision=DifficultyRecommendation.Decision.INCREASE,
                reason_code=DifficultyRecommendation.ReasonCode.CONSISTENT_HIGH_MASTERY,
                explanation=(
                    f"Player demonstrated sustained mastery over the last {window_size} sessions "
                    f"(average score: {avg_score}%, average mistakes: {avg_mistakes}). "
                    f"Gently stepping up to {new_difficulty} to provide fresh cognitive engagement."
                ),
                metrics=metrics
            )
        else:
            return AdaptiveResult(
                current_difficulty=current_difficulty,
                recommended_difficulty=current_difficulty,
                decision=DifficultyRecommendation.Decision.MAINTAIN,
                reason_code=DifficultyRecommendation.ReasonCode.MAX_DIFFICULTY_REACHED,
                explanation=(
                    f"Player is excelling at the highest difficulty level ({current_difficulty}) "
                    f"with an average score of {avg_score}%. Maintaining this level for rewarding practice."
                ),
                metrics=metrics
            )

    # -------------------------------------------------------------
    # Rule 3: Sustained Challenge (Repeated Low Scores)
    # -------------------------------------------------------------
    low_scores_count = sum(1 for s in scores if s <= LOW_SCORE_SINGLE_THRESHOLD)
    if avg_score <= LOW_SCORE_AVG_THRESHOLD or low_scores_count >= LOW_SCORE_COUNT_THRESHOLD:
        if curr_idx > 0:
            new_difficulty = DIFFICULTY_LADDER[curr_idx - 1]
            return AdaptiveResult(
                current_difficulty=current_difficulty,
                recommended_difficulty=new_difficulty,
                decision=DifficultyRecommendation.Decision.DECREASE,
                reason_code=DifficultyRecommendation.ReasonCode.SUSTAINED_CHALLENGE,
                explanation=(
                    f"Recent sessions indicate persistent challenge (average score: {avg_score}%). "
                    f"Easing difficulty to {new_difficulty} to restore a relaxed, rewarding atmosphere "
                    f"and reinforce feelings of success. (Personalized comfort adjustment, not a medical assessment)."
                ),
                metrics=metrics
            )
        else:
            return AdaptiveResult(
                current_difficulty=current_difficulty,
                recommended_difficulty=current_difficulty,
                decision=DifficultyRecommendation.Decision.MAINTAIN,
                reason_code=DifficultyRecommendation.ReasonCode.MIN_DIFFICULTY_REACHED,
                explanation=(
                    f"Maintaining Gentle ({current_difficulty}) mode to preserve comfort, dignity, "
                    f"and familiar reassurance."
                ),
                metrics=metrics
            )

    # -------------------------------------------------------------
    # Rule 4: Rising Mistake Trend (Fatigue / Frustration Prevention)
    # Note: window is newest-first: window[0] is newest, window[2] is oldest
    # Chronological: oldest=mistakes[2], middle=mistakes[1], newest=mistakes[0]
    # -------------------------------------------------------------
    m_oldest = mistakes[-1]
    m_middle = mistakes[1] if len(mistakes) > 2 else mistakes[-1]
    m_newest = mistakes[0]

    strictly_rising_mistakes = (m_newest > m_middle > m_oldest)
    spike_in_mistakes = (m_newest >= LATEST_MISTAKE_SPIKE and avg_mistakes >= MISTAKE_FATIGUE_THRESHOLD and m_newest > m_oldest)

    if strictly_rising_mistakes or spike_in_mistakes:
        if curr_idx > 0:
            new_difficulty = DIFFICULTY_LADDER[curr_idx - 1]
            return AdaptiveResult(
                current_difficulty=current_difficulty,
                recommended_difficulty=new_difficulty,
                decision=DifficultyRecommendation.Decision.DECREASE,
                reason_code=DifficultyRecommendation.ReasonCode.RISING_MISTAKES,
                explanation=(
                    f"Observed rising hesitation and mistakes over recent sessions "
                    f"(latest mistakes: {m_newest}, average: {avg_mistakes}). "
                    f"Easing to {new_difficulty} to prevent fatigue and support an enjoyable experience."
                ),
                metrics=metrics
            )
        else:
            return AdaptiveResult(
                current_difficulty=current_difficulty,
                recommended_difficulty=current_difficulty,
                decision=DifficultyRecommendation.Decision.MAINTAIN,
                reason_code=DifficultyRecommendation.ReasonCode.MIN_DIFFICULTY_REACHED,
                explanation=(
                    f"Maintaining Gentle ({current_difficulty}) mode to keep tasks calming and stress-free."
                ),
                metrics=metrics
            )

    # -------------------------------------------------------------
    # Rule 5: Inconsistent Performance / Normal Day-to-Day Variance
    # -------------------------------------------------------------
    return AdaptiveResult(
        current_difficulty=current_difficulty,
        recommended_difficulty=current_difficulty,
        decision=DifficultyRecommendation.Decision.MAINTAIN,
        reason_code=DifficultyRecommendation.ReasonCode.INCONSISTENT_PERFORMANCE,
        explanation=(
            f"Performance shows normal day-to-day variance (average score: {avg_score}%, "
            f"range: {min_score}% - {max_score_in_window}%). "
            f"Maintaining {current_difficulty} to encourage steady practice and familiarity."
        ),
        metrics=metrics
    )


def process_session_adaptive_difficulty(session: GameSession) -> DifficultyRecommendation:
    """
    Integration entry point called after a GameSession is saved.
    Retrieves recent completed sessions for the patient and game,
    evaluates adaptive difficulty, records the recommendation, and returns it.
    """
    patient = session.patient
    game = session.game
    current_difficulty = session.difficulty_level or game.difficulty_level or 'EASY'

    # Retrieve recent completed sessions for this patient and game
    recent_sessions = list(
        GameSession.objects.filter(
            patient=patient,
            game=game,
            completion_status=GameSession.CompletionStatus.COMPLETED
        ).order_by('-session_date')[:WINDOW_SIZE]
    )

    # Evaluate rules
    result = evaluate_adaptive_difficulty(
        current_difficulty=current_difficulty,
        recent_sessions=recent_sessions,
        window_size=WINDOW_SIZE
    )

    # Save Recommendation Record
    recommendation = DifficultyRecommendation.objects.create(
        patient=patient,
        game=game,
        current_difficulty=result.current_difficulty,
        recommended_difficulty=result.recommended_difficulty,
        decision=result.decision,
        reason_code=result.reason_code,
        explanation=result.explanation,
        metrics_evaluated=result.metrics
    )

    return recommendation
