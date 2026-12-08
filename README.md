# Social Battery deployment skeleton

A Flask backend and a React frontend built with Vite. The page (`frontend/index.html`) loads, then its React app (`frontend/src/App.jsx`) asks the backend's `/api/sample` route for up to 3 rows × 3 columns of the `daily_fatigue` table in the team's Railway Postgres and draws them as a table. The backend (`app.py`) queries the database on each request; it does not read local CSV files.

`GET /api/nudges` runs the team's v1 regression on logged person-days and returns each day's predicted fatigue and whether the app would nudge that user to recharge (predicted 7+). It remains on v1 because the database has no daily lifestyle inputs. See `model/INTEGRATION.md` for that route.

On the page, a user enters interactions, sleep, caffeine, stress, and four yes/no daily context fields. `POST /api/predict` uses the v1 regression plus a fitted random forest correction, then applies the same 7-or-higher nudge rule. The endpoint does not use the database. The forest is experimental: it was trained and evaluated on synthetic user-days from the [model repository](https://github.com/tk3719-arch/group4-social-battery-model). Its saved artifact is `model/fatigue_v2_forest.joblib`; the endpoint needs all daily context fields and rejects missing values. The app's interaction categories and four-decimal day shares match the v2 training data.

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

The Dockerfile already copies the `model/` directory into the Python image. Its Python dependencies include the versions used to serialize the forest. To check the form prediction against a held-out synthetic row, run `python -m unittest discover -s tests` after installing `requirements.txt`. To score past database days with the forest, first add storage and collection for the seven new daily inputs; do not fill missing history with guessed values.

## Model

The fatigue model now lives in its own repo: https://github.com/tk3719-arch/group4-social-battery-model
