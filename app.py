"""Social Battery: a Flask backend that serves one page and three JSON routes.

GET  /             -> the built React page (frontend/dist/index.html)
GET  /api/sample   -> up to 3 rows x 3 columns from the daily_fatigue table
GET  /api/nudges   -> v1 predictions for logged person-days (model/INTEGRATION.md)
POST /api/predict  -> experimental v1-plus-forest prediction for form inputs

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
from model.fatigue_v2_forest import CATEGORIES as V2_CATEGORIES
from model.fatigue_v2_forest import day_features as v2_day_features
from model.fatigue_v2_forest import predict_fatigue as predict_fatigue_v2
from model.nudge_rule import TIRED_AT, decide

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


def database_url():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not set")
    return url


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


@app.post("/api/predict")
def predict():
    """Predict a user-entered day with the v1 regression plus v2 forest."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return jsonify(error="Send a JSON object with the day's inputs."), 400
    if type(body.get("weekend")) is not bool:
        return jsonify(error="Weekend must be true or false."), 400
    raw = body.get("interactions")
    if not isinstance(raw, list) or not raw:
        return jsonify(error="Add at least one interaction."), 400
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
    context = {"sleep_hours": float(sleep), "caffeine_mg": caffeine,
               "stress_1to5": stress,
               **{flag: int(body[flag]) for flag in flags}}
    features = v2_day_features(interactions, weekend=body["weekend"], context=context)
    predicted = predict_fatigue_v2(features)
    return jsonify(
        model_version="v2-forest",
        experimental=True,
        tired_at=TIRED_AT,
        interaction_count=len(interactions),
        predicted_fatigue=round(predicted, 2),
        decision=decide(predicted),
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")))
