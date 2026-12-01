"""Social Battery fatigue model v1, fitted. No imports, no fitting.

v1 is M5 from the team spreadsheet: an ordinary least squares regression of
fatigue_score (1 = fully charged, 10 = drained) on five features of one
person's day. It was fit by analysis/fatigue_model.py in the model repo on
8 person-days logged 14-19 October 2026; the numbers below are copied from
that fit (analysis/fatigue_model_results.json, "coefficients").

    predicted fatigue = 5.4145
                        - 0.7465 x interaction_count
                        + 36.1834 x social_day_share
                        + 41.9862 x academic_day_share
                        + 110.1928 x work_day_share
                        - 4.7108 x weekend_indicator

A day share is that category's minutes / 1,440 (the minutes in a day).
Predictions are not clipped to 1-10; with 8 days of data, days unlike the
logged ones can land outside that range.
"""

INTERCEPT = 5.414538442689083
COEFFICIENTS = {
    "interaction_count": -0.7464968661873007,
    "social_day_share": 36.1834422796945,
    "academic_day_share": 41.98618702221492,
    "work_day_share": 110.1927883860732,
    "weekend_indicator": -4.71078525319275,
}

MINUTES_PER_DAY = 1440

# Interaction type (any case) -> category. Types not listed here, such as
# "class discussion", still count as an interaction but add to no share.
CATEGORIES = {
    "group work": "academic",
    "study": "academic",
    "lecture": "academic",
    "teacher": "academic",
    "work meeting": "work",
    "friend": "social",
    "family": "social",
}


def day_features(interactions, weekend):
    """The five model inputs for one person's day.

    interactions: list of (type, minutes) pairs, one per logged interaction.
    weekend: True for Saturday or Sunday.
    """
    minutes = {"social": 0, "academic": 0, "work": 0}
    for kind, mins in interactions:
        category = CATEGORIES.get(" ".join(kind.split()).lower())
        if category:
            minutes[category] += mins
    return {
        "interaction_count": len(interactions),
        "social_day_share": minutes["social"] / MINUTES_PER_DAY,
        "academic_day_share": minutes["academic"] / MINUTES_PER_DAY,
        "work_day_share": minutes["work"] / MINUTES_PER_DAY,
        "weekend_indicator": int(bool(weekend)),
    }


def predict_fatigue(features):
    """v1's predicted fatigue score for one day's features (from day_features)."""
    return INTERCEPT + sum(coef * features[name] for name, coef in COEFFICIENTS.items())
