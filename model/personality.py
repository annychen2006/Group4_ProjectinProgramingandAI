"""Social Battery personality adjustment. No imports, no fitting.

Shifts a predicted fatigue score (1 = fully charged, 10 = drained) for whether
the user is introverted or extroverted:

    adjustment = -trait x 0.12 x hours of social time that day (at most 8 counted)

    trait: introvert -1, ambivert 0, extrovert +1
    introvert, 4 social hours:  +0.48 points
    extrovert, 4 social hours:  -0.48 points
    anyone, no social time:      0

The size does not come from the team's data. The pilot logs have no
personality column, and the synthetic v2 data has a personality effect that
the team wrote into the simulation. It comes from a published trial:

    Jacques-Hamilton, Sun & Smillie (2019). Costs and benefits of acting
    extraverted: A randomized controlled trial. Journal of Experimental
    Psychology: General, 148(9). https://doi.org/10.1037/xge0000516

    147 adults acted extraverted, or not, in their interactions for a week.
    Momentary tiredness ("How tired do you feel / how much do you feel the
    need to recharge right now?", 0-10) rose for introverts and fell for
    extraverts: condition x trait extraversion = -1.42 (SE 0.50) per point of
    trait extraversion on a 1-5 scale.

How 0.12 follows from that (analysis/personality_check.py repeats the sum):
    -1.42 per trait point x 0.52 trait points per standard deviation
        = 0.74 tiredness points (0-10) per standard deviation of the trait
    x 9/10 to move from a 0-10 scale to this app's 1-10 scale = 0.66
    / 5.6 social hours a day in the trial (21 of every 60 waking minutes)
        = 0.12 points per social hour, per standard deviation

Introvert and extrovert are treated as one standard deviation below and above
average. This is one trial; two smaller diary studies found no difference
between introverts and extraverts (analysis/personality_evidence.md), so the
effect is deliberately small and capped at about one point.
"""

TRAITS = {"introvert": -1, "ambivert": 0, "extrovert": 1}

POINTS_PER_SOCIAL_HOUR = 0.12   # per standard deviation of trait extraversion
MAX_SOCIAL_HOURS = 8            # hours beyond this add nothing more
LOWEST, HIGHEST = 1, 10


def adjustment(personality, social_hours):
    """Fatigue points to add for this personality and this much social time.

    personality: "introvert", "ambivert" or "extrovert" (any case).
    social_hours: hours that day spent with friends, family, dates or groups.
    """
    trait = TRAITS[personality.strip().lower()]
    hours = min(max(social_hours, 0), MAX_SOCIAL_HOURS)
    return -trait * POINTS_PER_SOCIAL_HOUR * hours


def adjust(predicted_fatigue, personality, social_hours):
    """The prediction after the personality adjustment, kept inside 1-10."""
    adjusted = predicted_fatigue + adjustment(personality, social_hours)
    return min(HIGHEST, max(LOWEST, adjusted))
