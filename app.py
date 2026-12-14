"""Social Battery: a Flask backend that serves one page and three JSON routes.

GET  /             -> the built React page (frontend/dist/index.html)
GET  /api/sample   -> up to 3 rows x 3 columns from the daily_fatigue table
GET  /api/nudges   -> v1 predictions for logged person-days (model/INTEGRATION.md)
POST /api/predict  -> experimental v2 prediction for form inputs (a regression
                      plus a forest; more interaction time never lowers it),
                      shifted for the user's personality (introvert, ambivert
                      or extrovert) when the request gives one, and also given
                      as a battery level from 0% (drained) to 100% (charged)

The page is a React app in frontend/. `npm run build` there writes
frontend/dist, which this app serves; in development the Vite dev server
serves the page instead and proxies /api here.

The database address comes from DATABASE_URL (in .env locally, in
Railway's Variables when deployed); it is never written in the code.
"""

import math
import os
from itertools import groupby

import psycopg
from dotenv import load_dotenv
from flask import Flask, jsonify, request

from model.fatigue_v1 import MINUTES_PER_DAY, day_features, predict_fatigue
from model.fatigue_v2_monotone import CATEGORIES as V2_CATEGORIES
from model.fatigue_v2_monotone import day_features as v2_day_features
from model.fatigue_v2_monotone import raw_fatigue as raw_fatigue_v2
from model.nudge_rule import TIRED_AT, decide
from model.personality import HIGHEST, LOWEST, TRAITS, adjust, adjustment

load_dotenv()
app = Flask(__name__, static_folder="frontend/dist", static_url_path="")

SAMPLE_SQL = """
    SELECT user_id, log_date, fatigue_score
    FROM daily_fatigue
    ORDER BY log_date, user_id
    LIMIT 3
"""

INTERACTIONS_SQL = """
    SELECT i.user_id, i.interaction_date, t.name, i.duration_min
    FROM interactions i
    JOIN interaction_types t ON t.id = i.type_id
    ORDER BY i.interaction_date, i.user_id, i.id
"""


class DatabaseNotConfigured(RuntimeError):
    pass


def database_url():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise DatabaseNotConfigured("DATABASE_URL is not set")
    return url


@app.errorhandler(DatabaseNotConfigured)
@app.errorhandler(psycopg.OperationalError)
def database_unavailable(error):
    """A readable answer instead of a bare 500 when the database can't be reached."""
    app.logger.error("database unavailable: %s", type(error).__name__)
    return jsonify(error="The database is not available right now."), 503


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.get("/api/sample")
def sample():
    with psycopg.connect(database_url()) as connection:
        with connection.cursor() as cursor:
            cursor.execute(SAMPLE_SQL)
            columns = [column.name for column in cursor.description]
            rows = [[str(value) for value in row] for row in cursor.fetchall()]
    return jsonify(columns=columns, rows=rows)


@app.get("/api/nudges")
def nudges():
    with psycopg.connect(database_url()) as connection:
        with connection.cursor() as cursor:
            cursor.execute(INTERACTIONS_SQL)
            rows = cursor.fetchall()

    days = []
    for (user_id, day), day_rows in groupby(rows, key=lambda row: (row[0], row[1])):
        interactions = [(type_name, minutes) for _, _, type_name, minutes in day_rows]
        predicted = predict_fatigue(day_features(interactions, weekend=day.weekday() >= 5))
        days.append({
            "user_id": user_id,
            "date": day.isoformat(),
            "interaction_count": len(interactions),
            "predicted_fatigue": round(predicted, 2),
            "decision": decide(predicted),
        })
    return jsonify(
        tired_at=TIRED_AT,
        days_scored=len(days),
        nudges=sum(d["decision"] == "nudge" for d in days),
        days=days,
    )


def battery_percent(fatigue):
    """Fatigue (1 = fully charged, 10 = drained) as a battery level: 1 -> 100%, 10 -> 0%."""
    level = (HIGHEST - fatigue) / (HIGHEST - LOWEST) * 100
    return round(min(100, max(0, level)))


@app.post("/api/predict")
def predict():
    """Predict a user-entered day with v2: a regression plus a lifestyle forest."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="Send a JSON object with the day's inputs."), 400
    if type(body.get("weekend")) is not bool:
        return jsonify(error="Weekend must be true or false."), 400
    raw = body.get("interactions")
    # An empty list is a real day: the person saw nobody.
    if not isinstance(raw, list):
        return jsonify(error="Interactions must be a list; it may be empty."), 400
    interactions = []
    for item in raw:
        kind = item.get("type") if isinstance(item, dict) else None
        minutes = item.get("minutes") if isinstance(item, dict) else None
        if not isinstance(kind, str) or not kind.strip():
            return jsonify(error="Each interaction needs a type."), 400
        if " ".join(kind.split()).casefold() not in V2_CATEGORIES:
            return jsonify(error=f"Unknown interaction type: {kind}."), 400
        if not isinstance(minutes, int) or isinstance(minutes, bool) or minutes <= 0:
            return jsonify(error="Minutes must be a whole number above 0."), 400
        interactions.append((kind, minutes))
    if sum(minutes for _, minutes in interactions) > MINUTES_PER_DAY:
        return jsonify(error="That is more than 24 hours of interactions."), 400

    sleep = body.get("sleep_hours")
    if (isinstance(sleep, bool) or not isinstance(sleep, (int, float))
            or not math.isfinite(sleep) or not 0 <= sleep <= 24):
        return jsonify(error="Sleep hours must be a number from 0 to 24."), 400
    caffeine = body.get("caffeine_mg")
    if type(caffeine) is not int or not 0 <= caffeine <= 2000:
        return jsonify(error="Caffeine must be a whole number from 0 to 2000 mg."), 400
    stress = body.get("stress_1to5")
    if type(stress) is not int or not 1 <= stress <= 5:
        return jsonify(error="Stress must be a whole number from 1 to 5."), 400
    flags = ("exercise", "downtime", "high_screen_time", "long_commute")
    for flag in flags:
        if type(body.get(flag)) is not bool:
            return jsonify(error=f"{flag} must be true or false."), 400
    # Optional: who the user is. Without it the prediction is the model's alone.
    personality = body.get("personality")
    if personality is not None:
        if not isinstance(personality, str) or personality.strip().lower() not in TRAITS:
            return jsonify(error="Personality must be introvert, ambivert or extrovert."), 400
        personality = personality.strip().lower()

    context = {"sleep_hours": float(sleep), "caffeine_mg": caffeine,
               "stress_1to5": stress,
               **{flag: int(body[flag]) for flag in flags}}
    features = v2_day_features(interactions, weekend=body["weekend"], context=context)
    raw = raw_fatigue_v2(features)
    base = min(HIGHEST, max(LOWEST, raw))
    social_hours = sum(
        minutes for kind, minutes in interactions
        if V2_CATEGORIES[" ".join(kind.split()).casefold()] == "social"
    ) / 60
    # The shift goes on before the estimate is held to 1-10. Added after, an extrovert's
    # discount would keep growing on a day already at 10, and more social time would lower it.
    predicted = adjust(raw, personality, social_hours) if personality else base
    return jsonify(
        model_version="v2-monotone",
        experimental=True,
        tired_at=TIRED_AT,
        interaction_count=len(interactions),
        personality=personality,
        social_hours=round(social_hours, 2),
        base_prediction=round(base, 2),
        personality_adjustment=round(adjustment(personality, social_hours), 2) if personality else 0.0,
        predicted_fatigue=round(predicted, 2),
        battery_percent=battery_percent(predicted),
        recharge_at_percent=battery_percent(TIRED_AT),
        decision=decide(predicted),
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")))
