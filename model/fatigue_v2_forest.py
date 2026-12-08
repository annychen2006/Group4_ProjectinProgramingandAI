"""Serve the synthetic-data forest as a correction to the fixed v1 regression."""

from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from model.fatigue_v1 import MINUTES_PER_DAY, predict_fatigue as predict_v1


MODEL_PATH = Path(__file__).with_name("fatigue_v2_forest.joblib")
FEATURES = (
    "v1_prediction", "interaction_count", "social_day_share",
    "academic_day_share", "work_day_share", "weekend_indicator",
    "sleep_hours", "caffeine_mg", "exercise", "stress_1to5",
    "downtime", "high_screen_time", "long_commute",
)
CATEGORIES = {
    "friend": "social", "family": "social", "party / group hangout": "social",
    "date": "social", "lecture": "academic", "class discussion": "academic",
    "group work": "academic", "study group": "academic",
    "teacher / office hours": "academic", "work meeting": "work",
    "work shift": "work", "networking / interview": "work",
    # Existing app clients may still send the v1 names.
    "study": "academic", "teacher": "academic",
}


@lru_cache(maxsize=1)
def fitted_forest():
    artifact = joblib.load(MODEL_PATH)
    if tuple(artifact["features"]) != FEATURES:
        raise ValueError("Forest artifact and application features do not match")
    return artifact["estimator"]


def day_features(interactions, weekend, context):
    """Build features with the same categories and 4-decimal shares as v2 data."""
    minutes = {"social": 0, "academic": 0, "work": 0}
    for kind, duration in interactions:
        category = CATEGORIES[" ".join(kind.split()).casefold()]
        minutes[category] += duration
    return {
        "interaction_count": len(interactions),
        "social_day_share": round(minutes["social"] / MINUTES_PER_DAY, 4),
        "academic_day_share": round(minutes["academic"] / MINUTES_PER_DAY, 4),
        "work_day_share": round(minutes["work"] / MINUTES_PER_DAY, 4),
        "weekend_indicator": int(weekend),
        **context,
    }


def predict_fatigue(features):
    baseline = predict_v1(features)
    row = {**features, "v1_prediction": baseline}
    correction = fitted_forest().predict(pd.DataFrame([row], columns=FEATURES))[0]
    return min(10.0, max(1.0, float(baseline + correction)))
