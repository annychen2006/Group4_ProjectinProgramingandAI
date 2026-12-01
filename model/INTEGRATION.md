# Integrating the Social Battery model into the app

For an agent working inside the app repo (Group4_ProjectinProgramingandAI) that has not seen the model repo.

## 1. What these two files do

`fatigue_v1.py` is the fitted fatigue model: six regression numbers written into the file, a function that turns one person's day of interactions into the model's five inputs, and a function that predicts that day's fatigue score (1 = fully charged, 10 = drained). `nudge_rule.py` is the decision: if the predicted fatigue is 7 or more, the app nudges the user to recharge; otherwise it stays quiet. Neither file imports anything, and neither fits or evaluates anything; that code stays in the model repo.

## 2. Files to copy

| From the model repo | To the app repo |
|---|---|
| `model/fatigue_v1.py` | `model/fatigue_v1.py` |
| `model/nudge_rule.py` | `model/nudge_rule.py` |
| `model/INTEGRATION.md` | `model/INTEGRATION.md` |

Import them in `app.py` as `from model.fatigue_v1 import day_features, predict_fatigue` and `from model.nudge_rule import decide`. **Do not edit these files to fit the app; the app adapts to them.** Do not add scikit-learn, statsmodels, pandas or numpy to the app.

## 3. The functions

`day_features(interactions, weekend) -> dict`
- `interactions`: list of `(type, minutes)` pairs, one per interaction that person logged that day. Type is matched case-insensitively.
- `weekend`: `True` for Saturday or Sunday.
- Returns the five inputs: `interaction_count`, `social_day_share`, `academic_day_share`, `work_day_share`, `weekend_indicator`.

```python
day_features([("Lecture", 120), ("Friend", 30)], weekend=False)
# {'interaction_count': 2, 'social_day_share': 0.0208, 'academic_day_share': 0.0833,
#  'work_day_share': 0.0, 'weekend_indicator': 0}      (shares rounded here)
```

`predict_fatigue(features) -> float`: predicted fatigue for one day; `features` is the dict from `day_features`. Not clipped to 1–10.

```python
predict_fatigue(day_features([("Lecture", 120), ("Friend", 30)], weekend=False))  # 8.1742
```

`decide(predicted_fatigue) -> str`: `"nudge"` if `predicted_fatigue >= 7` (`TIRED_AT`), else `"stay quiet"`.

```python
decide(8.04)  # 'nudge'
decide(5.48)  # 'stay quiet'
```

## 4. Where the data comes from

The model was built from `data/interactions.csv`. The app reads Postgres; `schema.sql` defines the tables and `seed.py` loads the CSV into them.

| Model input | CSV | Database |
|---|---|---|
| the person | `Name` | `interactions.user_id` (→ `users.id`; `users.name` holds the CSV name) |
| the day | `date` | `interactions.interaction_date` (DATE) |
| interaction type | `type` | `interaction_types.name`, joined on `interactions.type_id = interaction_types.id` |
| minutes | `duration_min` | `interactions.duration_min` |
| weekend | derived from `date` | derived from `interaction_date`: Saturday or Sunday (`date.weekday() >= 5` in Python) |

Differences from the CSV:
- `seed.py` stores types in title case ("group work" → "Group Work", "class discussion" → "Class Discussion"). `day_features` ignores case, so pass the names as stored.
- The CSV has rows that repeat exactly (for example two 10-minute Friend chats on one day). `seed.py` keeps each copy, so `interaction_count` matches; do not use `DISTINCT`.
- One model day = all `interactions` rows with the same `user_id` and `interaction_date`. `daily_fatigue` is the outcome the model was fit on; it is not a model input.

## 5. Backend: `GET /api/nudges`

Read every interaction with its type name:

```sql
SELECT i.user_id, i.interaction_date, t.name, i.duration_min
FROM interactions i
JOIN interaction_types t ON t.id = i.type_id
ORDER BY i.interaction_date, i.user_id, i.id
```

Group the rows by `(user_id, interaction_date)`. For each day call `day_features` (with `weekend` from the date), then `predict_fatigue`, then `decide`. Return:

```json
{
  "tired_at": 7,
  "days_scored": 8,
  "nudges": 5,
  "days": [
    {"user_id": 1, "date": "2026-10-14", "interaction_count": 3,
     "predicted_fatigue": 7.55, "decision": "nudge"}
  ]
}
```

`predicted_fatigue` rounded to 2 decimals; `date` as `YYYY-MM-DD`. Identify people by `user_id` only; do not return names. Read `DATABASE_URL` from the environment as the existing route does.

## 6. Frontend

Nothing yet. A page can later call `GET /api/nudges` and show, for each item in `days`, the date, the predicted fatigue and the decision; `nudges` / `days_scored` give the summary.

## 7. Packaging

The Dockerfile copies files one by one; add `COPY model ./model` next to `COPY app.py .`, or the deployed app fails with `ModuleNotFoundError: No module named 'model'`. `requirements.txt` needs no change.

## 8. Test

With `DATABASE_URL` set and the sample data loaded (`python seed.py`), run the app and:

```
curl http://127.0.0.1:5000/api/nudges
```

Expect `"days_scored": 8` and `"nudges": 5`. Per day (names for checking only; the endpoint returns `user_id`):

| Person | Date | Predicted | Decision |
|---|---|---|---|
| Taeyun | 2026-10-14 | 7.55 | nudge |
| Anny | 2026-10-17 | 5.48 | stay quiet |
| Taeyun | 2026-10-18 | 9.01 | nudge |
| Anny | 2026-10-18 | 1.47 | stay quiet |
| Bianca | 2026-10-18 | 8.04 | nudge |
| Zaid | 2026-10-19 | 8.82 | nudge |
| Anny | 2026-10-19 | 4.68 | stay quiet |
| Bianca | 2026-10-19 | 8.95 | nudge |

These come from `python analysis/check_model_files.py` in the model repo, which confirms the two files match the fit on all 8 days.
