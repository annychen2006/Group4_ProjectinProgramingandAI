# Social Battery deployment skeleton

A Flask backend and a React frontend built with Vite. The page (`frontend/index.html`) loads, then its React app (`frontend/src/App.jsx`) asks the backend's `/api/sample` route for up to 3 rows × 3 columns of the `daily_fatigue` table in the team's Railway Postgres and draws them as a table. The backend (`app.py`) queries the database on each request; it does not read local CSV files.

`GET /api/nudges` runs the team's v1 regression on logged person-days and returns each day's predicted fatigue and whether the app would nudge that user to recharge (predicted 7+). It remains on v1 because the database has no daily lifestyle inputs. See `model/INTEGRATION.md` for that route.

On the page, a user enters interactions, sleep, caffeine, stress, and four yes/no daily context fields. `POST /api/predict` uses V2, a regression plus a random forest correction, then applies the same 7-or-higher nudge rule. More interaction time or one more interaction never lowers the estimate: the regression's interaction slopes cannot be negative, and the forest sees only the inputs that are not about interactions (weekend, sleep, caffeine, stress and the four yes/no fields). The endpoint does not use the database. The model is experimental: it was trained and evaluated on synthetic user-days from the [model repository](https://github.com/tk3719-arch/group4-social-battery-model), whose `analysis/v2/monotone_report.md` has the comparison with V1 and the earlier forest. Its saved artifact is `model/fatigue_v2_monotone.joblib`, read by `model/fatigue_v2_monotone.py`; the endpoint needs all daily context fields and rejects missing values. `model/fatigue_v2_forest.py` and its `.joblib` are the forest served before this one, kept for comparison; the app no longer imports them. The app's interaction categories and four-decimal day shares match the v2 training data.

The form also asks whether the user is more introverted, in between, or more extroverted, and keeps the answer in the browser. When `POST /api/predict` receives `"personality": "introvert" | "ambivert" | "extrovert"`, it shifts the model's estimate by 0.12 fatigue points per hour of social time (friends, family, dates, group hangouts; at most 8 hours): up for introverts, down for extroverts, unchanged for ambiverts. The size comes from a published randomised trial, not from the team's data; `model/personality.py` has the rule and the model repository's `analysis/personality_evidence.md` has the research. The key is optional, so older clients get the model's estimate unchanged. The response reports `base_prediction` (before the shift), `personality_adjustment` and the final `predicted_fatigue`.

The page shows the estimate as a battery from 0% to 100% inside a phone-sized screen. `POST /api/predict` returns `battery_percent`, which is the fatigue estimate turned around: `(10 - predicted_fatigue) / 9 * 100`, so fatigue 1 is 100% and fatigue 10 is 0%. It also returns `recharge_at_percent` (33), the same nudge line as fatigue 7. On a real phone the frame disappears and the page fills the screen.

## Run locally

You need Python and Node.js (20.19 or newer; https://nodejs.org). Use two terminals, both starting in the repo folder.

One-time setup:

1. Create and activate a Python virtual environment.
2. Install packages: `pip install -r requirements.txt`.
3. Create an ignored `.env` file with `DATABASE_URL=<Railway DATABASE_PUBLIC_URL>`.

Terminal 1, the backend (Flask, port 5000):

```
python app.py
```

Terminal 2, the frontend (Vite dev server, port 5173):

```
cd frontend && npm install && npm run dev
```

Open `http://localhost:5173`. The Vite dev server serves the page and reloads it when you edit `frontend/src`; it passes `/api` requests on to Flask on port 5000.

To check the production build instead, run `cd frontend && npm run build`, then open `http://127.0.0.1:5000`: Flask serves the built page from `frontend/dist`. Until you build, that address shows "Not Found".

## Load the sample data

The team's sample logs are in `data/interactions.csv` and `data/daily_fatigue.csv`. With `DATABASE_URL` set, run `python seed.py` to load them. It creates the tables from `schema.sql` if needed and only adds rows the database doesn't already have, so it is safe to run again. Interaction types are stored in title case, so "group work" and "Group Work" become one type.

Do not commit `.env` or paste the database URL into source code. The sample route reads `daily_fatigue`; historical nudges also read `interactions` and `interaction_types`.

## Deploy on Railway

Add this GitHub repository as a new service **inside the Railway project that already contains Postgres**. In the app service's Variables, set `DATABASE_URL` to `${{Postgres.DATABASE_URL}}` (use the database service's actual name if different). Railway will build the Dockerfile, which has two stages: Node builds the React frontend, then the Python image copies in that build and Flask serves it. In the app service's networking settings, generate a public domain and open that domain to verify the page.

The app service's public URL is the assignment deliverable; the Postgres public URL is a database connection string and should not be submitted.

The Dockerfile already copies the `model/` directory into the Python image. Its Python dependencies include the versions used to serialize the model. To check the form prediction against a held-out synthetic row, and that longer days never get a lower estimate, run `python -m unittest discover -s tests` after installing `requirements.txt`. To score past database days with V2, first add storage and collection for the seven new daily inputs; do not fill missing history with guessed values.

## Model

The fatigue model now lives in its own repo: https://github.com/tk3719-arch/group4-social-battery-model
