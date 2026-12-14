"""Check the personality adjustment on POST /api/predict and the database error answer."""

import os
import unittest
from unittest import mock

from app import app
from model.personality import adjust, adjustment
from tests.test_prediction import EXAMPLE   # 8.88 from the model; 90 minutes of Family


class PersonalityTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def predict(self, **changes):
        return self.client.post("/api/predict", json={**EXAMPLE, **changes})

    def test_no_personality_leaves_the_model_estimate(self):
        result = self.predict().get_json()
        self.assertEqual(result["predicted_fatigue"], 8.88)
        self.assertEqual(result["personality_adjustment"], 0.0)
        self.assertIsNone(result["personality"])

    def test_introvert_up_extrovert_down_ambivert_unchanged(self):
        # 1.5 social hours x 0.12 = 0.18 points.
        expected = {"introvert": (9.06, 0.18), "ambivert": (8.88, 0.0), "extrovert": (8.7, -0.18)}
        for personality, (fatigue, shift) in expected.items():
            result = self.predict(personality=personality).get_json()
            self.assertEqual(result["predicted_fatigue"], fatigue, personality)
            self.assertEqual(result["personality_adjustment"], shift, personality)
            self.assertEqual(result["base_prediction"], 8.88)
            self.assertEqual(result["social_hours"], 1.5)

    def test_case_and_spaces_are_accepted(self):
        self.assertEqual(self.predict(personality=" Introvert ").get_json()["personality"], "introvert")

    def test_unknown_personality_is_rejected(self):
        for bad in ("shy", "", 3, True):
            response = self.predict(personality=bad)
            self.assertEqual(response.status_code, 400, bad)
            self.assertIn("Personality", response.get_json()["error"])

    def test_no_social_time_means_no_adjustment(self):
        result = self.predict(personality="introvert",
                              interactions=[{"type": "Lecture", "minutes": 120}]).get_json()
        self.assertEqual(result["personality_adjustment"], 0.0)
        self.assertEqual(result["predicted_fatigue"], result["base_prediction"])

    def test_adjustment_is_capped_and_stays_on_the_scale(self):
        self.assertAlmostEqual(adjustment("introvert", 8), 0.96)
        self.assertAlmostEqual(adjustment("introvert", 20), 0.96)
        self.assertAlmostEqual(adjustment("extrovert", 20), -0.96)
        self.assertEqual(adjust(9.8, "introvert", 8), 10)
        self.assertEqual(adjust(1.2, "extrovert", 8), 1)


class DatabaseErrorTest(unittest.TestCase):
    def test_missing_database_gives_a_readable_503(self):
        client = app.test_client()
        with mock.patch.dict(os.environ, {"DATABASE_URL": ""}):
            for path in ("/api/sample", "/api/nudges"):
                response = client.get(path)
                self.assertEqual(response.status_code, 503, path)
                self.assertIn("database", response.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
