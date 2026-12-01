# PRD: Social Battery header and form-first layout

Status: draft · Date: 2026-12-01 · Scope: frontend only

## Problem

The page opens with a raw database heading ("daily_fatigue sample") and a sample
table. The app's name isn't shown anywhere on the page, and the "Should I
recharge today?" form, which is the part users actually use, sits below the
table. A new user lands on test data instead of the tool.

## User

A student using Social Battery to decide whether to block out recharge time
today. They open the page, enter the day's interactions, and read the advice.
They don't need the sample table to do that. It's there as a reference.

## Acceptance criteria

Everything below can be checked by opening the page in a browser.

**Header**
1. The first thing on the page is "Social Battery" in large bold text (about
   2.5rem), clearly bigger than any other text on the page.
2. Directly under it is the tagline "Know when to recharge" in normal-size text.
3. The header has no background color, banner, or logo.
4. "Social Battery" is the page's only `<h1>`. The browser tab title stays
   "Social Battery".

**Layout on a wide screen (800px or wider)**
5. Below the header there are two columns side by side.
6. The left column holds the "Should I recharge today?" form, with the result
   line directly under the **Should I recharge?** button.
7. The right column holds the sample table, headed "daily_fatigue sample".
8. "daily_fatigue sample" is now an `<h2>`, the same size as "Should I recharge
   today?". Its wording doesn't change.
9. The page has no horizontal scroll bar.

**Layout on a narrow screen (under 800px, e.g. a phone)**
10. The columns stack in this order: header, form, result line, sample table.
11. The page has no horizontal scroll bar at 375px wide.

**Nothing else changes**
12. The form still works the same way: you can add rows, tick the weekend box,
    submit, and get the same prediction text as before.
13. The sample table still shows the same rows and columns. Loading and error
    messages still appear under it.

## Data needed

None new. The page keeps using the data it already loads:
- `GET /api/sample` for the sample table (columns and up to 3 rows from
  `daily_fatigue`)
- `POST /api/predict` for the form result

The header and tagline are fixed text written into the page.

## Endpoint contract

None. This is a frontend-only change. No endpoints are added, changed, or
removed, and `app.py` isn't touched.

## Screen

Wide screen (800px or wider):

```
Social Battery                                   <- h1, large bold
Know when to recharge                            <- tagline

+-------------------------------+  +-----------------------------+
| Should I recharge today?  (h2)|  | daily_fatigue sample   (h2) |
| Enter your day's interactions…|  | +------+------+------+      |
| [Interaction v] [Minutes]     |  | | col  | col  | col  |      |
| [Add another interaction]     |  | +------+------+------+      |
| [ ] It's a weekend day        |  | | ...  | ...  | ...  |      |
| [Should I recharge?]          |  | +------+------+------+      |
| Predicted fatigue: 6.2. ...   |  | (status message)            |
+-------------------------------+  +-----------------------------+
```

Narrow screen (under 800px):

```
Social Battery
Know when to recharge

Should I recharge today?
[form…]
[Should I recharge?]
Predicted fatigue: 6.2. ...

daily_fatigue sample
[table]
```

## Out of scope

- Any backend, database, or model change
- Changing form fields, wording, or the prediction text
- Colors, logos, a new font, or other styling beyond what the header and
  two-column layout need

## Implementation notes (for later)

- `frontend/src/App.jsx`: add the header, render `DayForm` before `Sample`
  inside a two-column wrapper, and change the sample heading to `<h2>`.
- `frontend/index.html`: the body is capped at `max-width: 640px`, which has to
  get wider (e.g. ~1000px) for two columns. Add the column and stacking CSS
  there too.
