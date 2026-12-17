"""Check the app route against a held-out row from the model experiment."""

import unittest

from app import app
from model.fatigue_v2_monotone import day_features, fitted


EXAMPLE = {
    "weekend": False,
    "interactions": [
        {"type": "Group Work", "minutes": 70},
        {"type": "Class discussion", "minutes": 20},
        {"type": "Lecture", "minutes": 145},
        {"type": "Family", "minutes": 50},
        {"type": "Family", "minutes": 40},
        {"type": "Lecture", "minutes": 100},
    ],
    "sleep_hours": 5.4,
    "caffeine_mg": 765,
    "exercise": True,
    "stress_1to5": 4,
    "downtime": True,
    "high_screen_time": True,
    "long_commute": False,
}


class PredictionTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_held_out_day_matches_saved_model_result(self):
        response = self.client.post("/api/predict", json=EXAMPLE)
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        # U02, 2026-10-12 in the model repo's monotone_test_predictions.csv.
        self.assertEqual(result["predicted_fatigue"], 8.88)
        self.assertEqual(result["decision"], "nudge")
        self.assertEqual(result["model_version"], "v2-monotone")
        self.assertTrue(result["experimental"])

    def test_class_discussion_contributes_to_academic_share(self):
        features = day_features([("Class discussion", 20)], False, {})
        self.assertEqual(features["academic_day_share"], 0.0139)

    def test_missing_context_is_rejected(self):
        response = self.client.post("/api/predict", json={
            "weekend": False, "interactions": EXAMPLE["interactions"]
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn("Sleep hours", response.get_json()["error"])

    def test_a_day_with_no_interactions_is_measured(self):
        response = self.client.post("/api/predict", json={**EXAMPLE, "interactions": []})
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["interaction_count"], 0)
        self.assertEqual(result["social_hours"], 0)
        self.assertEqual(result["personality_adjustment"], 0)
        # The same day with its interactions is more tiring than without them.
        self.assertLess(result["predicted_fatigue"], 8.88)

    def test_zero_interactions_is_accepted(self):
        body = {**EXAMPLE, "interactions": []}
        response = self.client.post("/api/predict", json=body)
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["interaction_count"], 0)
        self.assertGreaterEqual(result["predicted_fatigue"], 1.0)
        self.assertLessEqual(result["predicted_fatigue"], 10.0)
        self.assertIn(result["decision"], ("nudge", "stay quiet"))

    def test_non_list_interactions_is_rejected(self):
        body = {**EXAMPLE, "interactions": None}
        response = self.client.post("/api/predict", json=body)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Interactions must be a list", response.get_json()["error"])

    def test_unknown_type_is_rejected(self):
        body = {**EXAMPLE, "interactions": [{"type": "Unknown", "minutes": 20}]}
        response = self.client.post("/api/predict", json=body)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Unknown interaction type", response.get_json()["error"])

    def test_built_react_page_is_served(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'id="root"', response.data)
        response.close()


# A middling day (about fatigue 4), so the estimate has room to move in both directions.
TYPICAL_DAY = {
    "weekend": False, "interactions": [{"type": "Friend", "minutes": 30}],
    "sleep_hours": 7.0, "caffeine_mg": 95, "stress_1to5": 3,
    "exercise": False, "downtime": False, "high_screen_time": False, "long_commute": False,
}
HEAVY_DAY = {**TYPICAL_DAY, "sleep_hours": 5.0, "caffeine_mg": 400, "stress_1to5": 5,
             "exercise": False, "downtime": False, "high_screen_time": True, "long_commute": True}
ONE_OF_EACH = ("Friend", "Lecture", "Work shift")   # social, academic, work


class MoreTimeNeverLowersFatigueTest(unittest.TestCase):
    """The bug this model replaced: a longer lecture could raise the battery."""

    def setUp(self):
        self.client = app.test_client()

    def fatigue(self, body):
        response = self.client.post("/api/predict", json=body)
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        # A higher battery always means lower fatigue, so checking fatigue covers both.
        return result["predicted_fatigue"], result["battery_percent"]

    def test_longer_interaction_never_lowers_fatigue(self):
        for day in (TYPICAL_DAY, HEAVY_DAY):
            for who in (None, "introvert", "ambivert", "extrovert"):
                for kind in ONE_OF_EACH:
                    before = (0, 101)
                    for minutes in range(5, 605, 5):
                        body = {**day, "interactions": day["interactions"] + [{"type": kind, "minutes": minutes}]}
                        if who:
                            body["personality"] = who
                        after = self.fatigue(body)
                        self.assertGreaterEqual(after[0], before[0], (who, kind, minutes))
                        self.assertLessEqual(after[1], before[1], (who, kind, minutes))
                        before = after

    def test_one_more_interaction_never_lowers_fatigue(self):
        for who in (None, "introvert", "extrovert"):
            for kind in ONE_OF_EACH:
                rows, before = list(TYPICAL_DAY["interactions"]), 0
                for _ in range(12):
                    rows = rows + [{"type": kind, "minutes": 10}]
                    body = {**TYPICAL_DAY, "interactions": rows, **({"personality": who} if who else {})}
                    after = self.fatigue(body)[0]
                    self.assertGreaterEqual(after, before, (who, kind, len(rows)))
                    before = after

    def test_a_longer_lecture_moves_the_estimate(self):
        short = self.fatigue({**TYPICAL_DAY, "interactions": [{"type": "Lecture", "minutes": 120}]})[0]
        long = self.fatigue({**TYPICAL_DAY, "interactions": [{"type": "Lecture", "minutes": 150}]})[0]
        self.assertGreater(long, short)

    def test_extrovert_discount_is_smaller_than_the_social_slope(self):
        # An extrovert's hour of social time must still add fatigue: 0.12 off, more than 0.12 on.
        per_hour = fitted()["coefficients"]["social_day_share"] / 24
        self.assertGreater(per_hour, 0.12)


if __name__ == "__main__":
    unittest.main()
