// The page: the Social Battery header, the model run on the user's click, and
// the daily_fatigue sample beside it.

import { useEffect, useRef, useState } from "react";

const TYPES = ["Friend", "Family", "Lecture", "Study", "Group Work", "Teacher",
               "Work Meeting", "Class Discussion"];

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
  const range = data.predicted_fatigue > 10 || data.predicted_fatigue < 1
    ? " (outside 1–10: the model was fit on only 8 days, so days unlike those can land off the scale)"
    : "";
  return `Predicted fatigue: ${data.predicted_fatigue.toFixed(1)}${range}. ` +
    `Nudge at ${data.tired_at} or more. ${advice}`;
}

function DayForm() {
  const nextId = useRef(1);
  const [rows, setRows] = useState([{ id: 0, type: TYPES[0], minutes: "" }]);
  const [weekend, setWeekend] = useState(false);
  const [result, setResult] = useState("");

  function addRow() {
    setRows([...rows, { id: nextId.current++, type: TYPES[0], minutes: "" }]);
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
    setResult("Asking the model…");
    fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ weekend, interactions }),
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
      <p className="lede">Enter your day's interactions. The fatigue model predicts your fatigue (1 = fully charged, 10 = drained); at 7 or more, the app tells you to recharge.</p>
      <form id="day-form" onSubmit={submit}>
        <table id="day-rows">
          <tbody>
            <tr><th>Interaction</th><th>Minutes</th><th></th></tr>
            {rows.map((row) => (
              <tr key={row.id}>
                <td>
                  <select value={row.type} onChange={(e) => changeRow(row.id, "type", e.target.value)}>
                    {TYPES.map((type) => <option key={type} value={type}>{type}</option>)}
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
