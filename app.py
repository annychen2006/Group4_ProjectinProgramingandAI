"""Social Battery: a Flask backend that serves one page and one JSON route.

GET /            -> static/index.html (the page)
GET /api/sample  -> up to 3 rows x 3 columns from the daily_fatigue table

The database address comes from DATABASE_URL (in .env locally, in
Railway's Variables when deployed); it is never written in the code.
"""

import os

import psycopg
from dotenv import load_dotenv
from flask import Flask, jsonify

load_dotenv()
app = Flask(__name__)

SAMPLE_SQL = """
    SELECT user_id, log_date, fatigue_score
    FROM daily_fatigue
    ORDER BY log_date, user_id
    LIMIT 3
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


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")))
