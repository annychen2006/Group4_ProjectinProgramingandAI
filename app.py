"""Social Battery: a Flask backend that serves one page and two JSON routes.

GET /            -> static/index.html (the page)
GET /api/sample  -> up to 3 rows x 3 columns from the daily_fatigue table
GET /api/nudges  -> the fatigue model's prediction and nudge decision for
                    every logged person-day (model/INTEGRATION.md)

The database address comes from DATABASE_URL (in .env locally, in
Railway's Variables when deployed); it is never written in the code.
"""

import os
from itertools import groupby

import psycopg
from dotenv import load_dotenv
from flask import Flask, jsonify

from model.fatigue_v1 import day_features, predict_fatigue
from model.nudge_rule import TIRED_AT, decide

load_dotenv()
app = Flask(__name__)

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


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")))
