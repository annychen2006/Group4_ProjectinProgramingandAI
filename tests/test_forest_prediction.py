"""Check the app route against a held-out row from the model experiment."""

import unittest

from app import app
from model.fatigue_v2_forest import day_features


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


class ForestPredictionTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_held_out_day_matches_saved_model_result(self):
        response = self.client.post("/api/predict", json=EXAMPLE)
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        # U02, 2026-10-12 in the model repo's forest_test_predictions.csv.
        self.assertEqual(result["predicted_fatigue"], 8.29)
        self.assertEqual(result["decision"], "nudge")
        self.assertEqual(result["model_version"], "v2-forest")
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

    def test_unknown_type_is_rejected(self):
        body = {**EXAMPLE, "interactions": [{"type": "Unknown", "minutes": 20}]}
        response = self.client.post("/api/predict", json=body)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Unknown interaction type", response.get_json()["error"])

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

    def test_built_react_page_is_served(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'id="root"', response.data)
        response.close()


if __name__ == "__main__":
    unittest.main()
