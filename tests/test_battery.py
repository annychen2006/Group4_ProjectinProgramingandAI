"""Check the 0-100% battery level returned by POST /api/predict."""

import unittest

from app import app, battery_percent
from tests.test_prediction import EXAMPLE   # the model predicts fatigue 8.88 for this day


class BatteryTest(unittest.TestCase):
    def test_scale_ends_and_threshold(self):
        self.assertEqual(battery_percent(1), 100)    # fully charged
        self.assertEqual(battery_percent(10), 0)     # drained
        self.assertEqual(battery_percent(5.5), 50)
        self.assertEqual(battery_percent(7), 33)     # the nudge threshold
        self.assertEqual(battery_percent(12), 0)     # never outside 0-100
        self.assertEqual(battery_percent(-3), 100)

    def test_route_returns_the_battery_level(self):
        result = app.test_client().post("/api/predict", json=EXAMPLE).get_json()
        self.assertEqual(result["predicted_fatigue"], 8.88)
        self.assertEqual(result["battery_percent"], 12)       # (10 - 8.88) / 9
        self.assertEqual(result["recharge_at_percent"], 33)

    def test_personality_moves_the_battery(self):
        client = app.test_client()
        level = {who: client.post("/api/predict", json={**EXAMPLE, "personality": who}).get_json()["battery_percent"]
                 for who in ("introvert", "ambivert", "extrovert")}
        self.assertEqual(level, {"introvert": 10, "ambivert": 12, "extrovert": 14})


if __name__ == "__main__":
    unittest.main()
