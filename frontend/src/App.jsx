// The page: the Social Battery header, the model run on the user's click, and
// the daily_fatigue sample beside it.

import { useEffect, useRef, useState } from "react";

const INTERACTION_GROUPS = [
  {
    label: "Social",
    types: ["Friend", "Family", "Party / group hangout", "Date"],
  },
  {
    label: "Work",
    types: ["Work meeting", "Work shift", "Networking / interview"],
  },
  {
    label: "Academic",
    types: ["Lecture", "Class discussion", "Group Work", "Study group", "Teacher / office hours"],
  },
];

const DEFAULT_TYPE = INTERACTION_GROUPS[0].types[0];

function Sample() {
  const [data, setData] = useState({ columns: [], rows: [] });
  const [status, setStatus] = useState("Loading…");

  useEffect(() => {
    let current = true;
    fetch("/api/sample")
      .then((response) => {
        if (!response.ok) throw new Error(`server answered ${response.status}`);
        return response.json();
      })
      .then((loaded) => {
        if (!current) return;
        setData(loaded);
        setStatus(loaded.rows.length ? "" : "The table is empty.");
      })
      .catch((error) => {
        if (current) setStatus(`Could not load the sample: ${error.message}`);
      });
    return () => { current = false; };
  }, []);

  return (
    <>
      <h2>daily_fatigue sample</h2>
      <section className="panel">
        <table id="sample">
          <tbody>
            {data.columns.length > 0 && (
              <tr>{data.columns.map((column) => <th key={column}>{column}</th>)}</tr>
            )}
            {data.rows.map((row, r) => (
              <tr key={r}>{row.map((value, c) => <td key={c}>{value}</td>)}</tr>
            ))}
          </tbody>
        </table>
        <p id="status">{status}</p>
      </section>
    </>
  );
}

function resultText(data) {
  const advice = data.decision === "nudge"
    ? "Your battery is low: block some recharge time today."
    : "You're fine: no nudge today.";
  return `Experimental forest estimate: ${data.predicted_fatigue.toFixed(1)} / 10. ` +
    `Nudge at ${data.tired_at} or more. ${advice}`;
}

function DayForm() {
  const nextId = useRef(1);
  const [rows, setRows] = useState([{ id: 0, type: DEFAULT_TYPE, minutes: "" }]);
  const [weekend, setWeekend] = useState(false);
  const [sleepHours, setSleepHours] = useState("");
  const [caffeineMg, setCaffeineMg] = useState("");
  const [stress, setStress] = useState("");
  const [exercise, setExercise] = useState(false);
  const [downtime, setDowntime] = useState(false);
  const [highScreenTime, setHighScreenTime] = useState(false);
  const [longCommute, setLongCommute] = useState(false);
  const [result, setResult] = useState("");

  function addRow() {
    setRows([...rows, { id: nextId.current++, type: DEFAULT_TYPE, minutes: "" }]);
  }

  function removeRow(id) {
    setRows(rows.filter((row) => row.id !== id));
  }

  function changeRow(id, field, value) {
    setRows(rows.map((row) => (row.id === id ? { ...row, [field]: value } : row)));
  }

  function submit(event) {
    event.preventDefault();
    const interactions = rows
      .filter((row) => row.minutes.trim())
      .map((row) => ({ type: row.type, minutes: Number(row.minutes) }));
    if (!interactions.length) {
      setResult("Enter the minutes for at least one interaction.");
      return;
    }
    if (sleepHours === "" || caffeineMg === "" || stress === "") {
      setResult("Enter sleep, caffeine, and stress before predicting.");
      return;
    }
    setResult("Asking the model…");
    fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        weekend, interactions, sleep_hours: Number(sleepHours),
        caffeine_mg: Number(caffeineMg), stress_1to5: Number(stress),
        exercise, downtime, high_screen_time: highScreenTime,
        long_commute: longCommute,
      }),
    })
      .then((response) => response.json().then((data) => {
        if (!response.ok) throw new Error(data.error || `server answered ${response.status}`);
        return data;
      }))
      .then((data) => setResult(resultText(data)))
      .catch((error) => setResult(`Could not get a prediction: ${error.message}`));
  }

  return (
    <>
      <h2>Should I recharge today?</h2>
      <p className="lede">Enter your day's interactions and context. The forest estimates fatigue from 1 (charged) to 10 (drained). This model was trained on simulated data and is experimental.</p>
      <form id="day-form" onSubmit={submit}>
        <p className="interaction-note">
          Note: Texting and video calls should be organized under Social, Work, or Academic depending on what the interaction is.
        </p>
        <table id="day-rows">
          <tbody>
            <tr><th>Interaction</th><th>Minutes</th><th></th></tr>
            {rows.map((row) => (
              <tr key={row.id}>
                <td>
                  <select value={row.type} onChange={(e) => changeRow(row.id, "type", e.target.value)}>
                    {INTERACTION_GROUPS.map((group) => (
                      <optgroup key={group.label} label={group.label}>
                        {group.types.map((type) => (
                          <option key={type} value={type}>{type}</option>
                        ))}
                      </optgroup>
                    ))}
                  </select>
                </td>
                <td>
                  <input type="number" min="1" max="1440" step="1" placeholder="e.g. 60"
                         value={row.minutes}
                         onChange={(e) => changeRow(row.id, "minutes", e.target.value)} />
                </td>
                <td>
                  <button type="button" className="remove-row" aria-label="Delete this interaction"
                          onClick={() => removeRow(row.id)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="actions"><button type="button" id="add-row" onClick={addRow}>Add another interaction</button></p>
        <p className="weekend">
          <label>
            <input type="checkbox" id="weekend" checked={weekend}
                   onChange={(e) => setWeekend(e.target.checked)} /> It's a weekend day
          </label>
        </p>
        <fieldset className="day-context">
          <legend>About your day</legend>
          <div className="context-grid">
            <label>
              Sleep last night (hours)
              <input type="number" min="0" max="24" step="0.1" required
                     value={sleepHours} onChange={(e) => setSleepHours(e.target.value)} />
            </label>
            <label>
              Caffeine today (mg)
              <input type="number" min="0" max="2000" step="1" required
                     value={caffeineMg} onChange={(e) => setCaffeineMg(e.target.value)} />
            </label>
            <label>
              Stress (1 = low, 5 = high)
              <select required value={stress} onChange={(e) => setStress(e.target.value)}>
                <option value="">Choose a level</option>
                {[1, 2, 3, 4, 5].map((level) =>
                  <option key={level} value={level}>{level}</option>)}
              </select>
            </label>
          </div>
          <div className="context-flags">
            <label><input type="checkbox" checked={exercise}
                          onChange={(e) => setExercise(e.target.checked)} /> 20+ minutes of deliberate exercise</label>
            <label><input type="checkbox" checked={downtime}
                          onChange={(e) => setDowntime(e.target.checked)} /> Had real alone or recharge time</label>
            <label><input type="checkbox" checked={highScreenTime}
                          onChange={(e) => setHighScreenTime(e.target.checked)} /> More than 4 hours of screen time</label>
            <label><input type="checkbox" checked={longCommute}
                          onChange={(e) => setLongCommute(e.target.checked)} /> Commute over 30 minutes</label>
          </div>
        </fieldset>
        <p className="submit"><button type="submit">Should I recharge?</button></p>
      </form>
      <p id="result" aria-live="polite">{result}</p>
    </>
  );
}

export default function App() {
  return (
    <main>
      <header>
        <h1>Social Battery</h1>
        <p className="tagline">Know when to recharge</p>
      </header>
      <div className="columns">
        <section>
          <DayForm />
        </section>
        <section className="sample-column">
          <Sample />
        </section>
      </div>
    </main>
  );
}
