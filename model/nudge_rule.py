"""Social Battery decision rule: should the app tell this user to recharge?

Takes v1's predicted fatigue for a day (from fatigue_v1.predict_fatigue) and
returns the app's action. A day scored 7 or higher counts as a "tired" day,
so the app nudges ("your battery is low, block some recharge time") when it
predicts 7+, and otherwise stays quiet.

    predicted 8.04 vs threshold 7 -> "nudge"
    predicted 5.48 vs threshold 7 -> "stay quiet"
"""

TIRED_AT = 7


def decide(predicted_fatigue):
    """'nudge' if the predicted fatigue is at or above TIRED_AT, else 'stay quiet'."""
    return "nudge" if predicted_fatigue >= TIRED_AT else "stay quiet"
