"""Serve V2 so that more interaction time never lowers the fatigue estimate.

Two parts, both fitted by analysis/fatigue_v2_monotone.py on the synthetic v2
training users and saved in fatigue_v2_monotone.joblib:

1. A regression on all twelve inputs. Its four interaction slopes (count and
   the social, academic and work day shares) are not allowed below zero, so
   every added interaction or minute adds fatigue.
2. A forest that corrects the regression. It sees only the eight inputs that
   are not about interactions (weekend, sleep, caffeine, stress and the four
   yes/no fields), so it cannot undo part 1.

The forest served before this (fatigue_v2_forest.py) corrected the v1
regression in steps that depended on v1's own number, which let a longer
lecture lower the estimate.
"""

from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from model.fatigue_v1 import MINUTES_PER_DAY


MODEL_PATH = Path(__file__).with_name("fatigue_v2_monotone.joblib")
INTERACTION_FEATURES = (
    "interaction_count", "social_day_share", "academic_day_share", "work_day_share",
)
LIFESTYLE_FEATURES = (
    "weekend_indicator", "sleep_hours", "caffeine_mg", "exercise", "stress_1to5",
    "downtime", "high_screen_time", "long_commute",
)
FEATURES = INTERACTION_FEATURES + LIFESTYLE_FEATURES
LOWEST, HIGHEST = 1.0, 10.0
CATEGORIES = {
    "friend": "social", "family": "social", "party / group hangout": "social",
    "date": "social", "lecture": "academic", "class discussion": "academic",
    "group work": "academic", "study group": "academic",
    "teacher / office hours": "academic", "work meeting": "work",
    "work shift": "work", "networking / interview": "work",
    # Existing app clients may still send the v1 names.
    "study": "academic", "teacher": "academic",
}


def day_features(interactions, weekend, context):
    """The twelve model inputs, with the same categories and 4-decimal shares as the v2 data.

    interactions: list of (type, minutes) pairs. context: sleep_hours, caffeine_mg,
    stress_1to5, exercise, downtime, high_screen_time and long_commute.
    """
    minutes = {"social": 0, "academic": 0, "work": 0}
    for kind, duration in interactions:
        minutes[CATEGORIES[" ".join(kind.split()).casefold()]] += duration
    return {
        "interaction_count": len(interactions),
        "social_day_share": round(minutes["social"] / MINUTES_PER_DAY, 4),
        "academic_day_share": round(minutes["academic"] / MINUTES_PER_DAY, 4),
        "work_day_share": round(minutes["work"] / MINUTES_PER_DAY, 4),
        "weekend_indicator": int(weekend),
        **context,
    }


@lru_cache(maxsize=1)
def fitted():
    artifact = joblib.load(MODEL_PATH)
    if tuple(artifact["features"]) != FEATURES or tuple(artifact["forest_features"]) != LIFESTYLE_FEATURES:
        raise ValueError("Model artifact and application features do not match")
    if any(artifact["coefficients"][name] < 0 for name in INTERACTION_FEATURES):
        raise ValueError("An interaction slope is below zero")
    return artifact


def raw_fatigue(features):
    """The estimate before it is held to 1-10. Add a personality shift to this, then clip."""
    artifact = fitted()
    regression = artifact["intercept"] + sum(
        artifact["coefficients"][name] * features[name] for name in FEATURES
    )
    row = pd.DataFrame([features], columns=LIFESTYLE_FEATURES)
    return float(regression + artifact["estimator"].predict(row)[0])


def predict_fatigue(features):
    """Predicted fatigue for one day's features (from day_features), 1 = charged, 10 = drained."""
    return min(HIGHEST, max(LOWEST, raw_fatigue(features)))
