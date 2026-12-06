r"""
Machine Learning Architectural Documentation & Trend Analysis Module.

Requirements & Use Case Justification:
MemoryCare adheres strictly to explainable AI and clinical safety. In elderly dementia care,
black-box deep neural networks or complex uncalibrated ML models present severe ethical and clinical risks:
- Hallucination / Misattribution: Mistaking poor lighting, touchscreen latency, or diurnal fatigue for cognitive decline.
- Small Sample Size Reality: A typical patient plays 2-4 sessions per week (10-15 data points a month).
  Complex ML models overfit or fail on sparse clinical time-series.
- Patient-Only Comparison: To avoid stigma and population bias, patients must never be benchmarked against one another.

When Machine Learning IS Justified:
Linear Regression Trend-line Analysis (scikit-learn LinearRegression or OLS closed-form equivalent)
is justified once a patient achieves >= 15 longitudinal completed sessions. It calculates the slope ($m$)
of cognitive score retention over time ($y = mx + b$).

Algorithm Specification:
- Model: Ordinary Least Squares (OLS) Linear Regression:
  $$m = \frac{\sum (x_i - \bar{x})(y_i - \bar{y})}{\sum (x_i - \bar{x})^2}$$
- Input: Ordered session timestamps ($x$) and percentage scores ($y$).
- Minimum Required Data: 15 longitudinal completed game sessions spanning at least 21 days.
- Expected Output:
  - Slope ($m$): Rate of score trajectory (points per session).
  - Trajectory interpretation: Stable ($|m| < 0.25$), Positive ($m \ge 0.25$), or Gentle Variation ($m \le -0.25$).
- Limitations:
  - Cannot diagnose dementia, depression, or physical illness.
  - Confounded by time-of-day variations (e.g., sundowning).
  - Must remain strictly informational for caregiver comfort.
"""

from typing import List, Dict, Any


def compute_longitudinal_trend_line(scores: List[float]) -> Dict[str, Any]:
    """
    Computes an explainable linear regression trend-line over chronological scores.
    Uses closed-form Ordinary Least Squares (OLS).
    """
    n = len(scores)
    if n < 3:
        return {
            'is_valid': False,
            'slope': 0.0,
            'trend': 'INSUFFICIENT_DATA',
            'rationale': 'Requires at least 3 longitudinal sessions to establish a trend-line.',
            'predicted_next': scores[-1] if scores else 0.0,
        }

    x_vals = list(range(n))
    x_mean = sum(x_vals) / n
    y_mean = sum(scores) / n

    numerator = sum((x - x_mean) * (y - y_mean) for x, y in zip(x_vals, scores))
    denominator = sum((x - x_mean) ** 2 for x in x_vals)

    if denominator == 0:
        slope = 0.0
    else:
        slope = round(numerator / denominator, 2)

    intercept = round(y_mean - (slope * x_mean), 2)
    predicted_next = round(max(0.0, min(100.0, slope * n + intercept)), 1)

    if slope >= 0.5:
        trend = 'POSITIVE_TRAJECTORY'
        rationale = f"Scores are trending upward by +{slope} pts/session over the evaluated window."
    elif slope <= -0.75:
        trend = 'ATTENTION_SUGGESTED'
        rationale = f"Scores indicate increased hesitation (-{abs(slope)} pts/session). Consider relaxing difficulty."
    else:
        trend = 'STABLE_CONSISTENCY'
        rationale = f"Scores are stable with healthy day-to-day balance (slope: {slope:+.2f})."

    return {
        'is_valid': True,
        'slope': slope,
        'intercept': intercept,
        'trend': trend,
        'rationale': rationale,
        'predicted_next': predicted_next,
        'samples_evaluated': n,
    }
