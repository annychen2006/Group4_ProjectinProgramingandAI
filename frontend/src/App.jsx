// Social Battery, drawn as one phone screen: the battery on top, the day's
// inputs below it, and the daily_fatigue sample at the bottom.

import { useEffect, useRef, useState } from "react";

// The user's own detail, kept in this browser so they answer it once.
const PERSONALITY_KEY = "social-battery-personality";
const PERSONALITIES = [
  ["introvert", "Introvert"],
  ["ambivert", "In between"],
  ["extrovert", "Extrovert"],
];

function savedPersonality() {
  try {
    const saved = window.localStorage.getItem(PERSONALITY_KEY);
    return PERSONALITIES.some(([value]) => value === saved) ? saved : "";
  } catch {
    return "";
  }
}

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

const FLAGS = [
  ["exercise", "Exercised 20+ min"],
  ["downtime", "Had alone time"],
  ["high_screen_time", "4+ h of screens"],
  ["long_commute", "30+ min commute"],
];

// Battery level -> what the screen calls it. "low" is the backend's nudge decision.
const LEVELS = {
  idle: { label: "Not measured yet", advice: "Log your day below to see your battery." },
  high: { label: "Charged", advice: "You're fine: no nudge today." },
  ok: { label: "Running okay", advice: "You're fine: no nudge today." },
  low: { label: "Low", advice: "Your battery is low: block some recharge time today." },
};

function levelOf(data) {
  if (!data) return "idle";
  if (data.decision === "nudge") return "low";
  return data.battery_percent >= 67 ? "high" : "ok";
}

// Counts up to the new value so the number moves with the fill.
function useCountUp(target) {
  const [shown, setShown] = useState(target);
  const from = useRef(target);
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      from.current = target;
      setShown(target);
      return undefined;
    }
    const start = performance.now();
    const begin = from.current;
    let frame;
    const tick = (now) => {
      const t = Math.min(1, (now - start) / 800);
      const value = Math.round(begin + (target - begin) * (1 - (1 - t) ** 3));
      setShown(value);
      from.current = value;
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [target]);
  return shown;
}

function StatusBar() {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 20000);
    return () => clearInterval(timer);
  }, []);
  const time = now.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" }).replace(/\s?[AP]M$/i, "");
  return (
    <div className="status-bar" aria-hidden="true">
      <span className="clock">{time}</span>
      <span className="island" />
      <span className="status-icons">
        <svg viewBox="0 0 18 12" width="18" height="12"><rect x="0" y="8" width="3" height="4" rx="1" /><rect x="5" y="5" width="3" height="7" rx="1" /><rect x="10" y="2.5" width="3" height="9.5" rx="1" /><rect x="15" y="0" width="3" height="12" rx="1" /></svg>
        <svg viewBox="0 0 26 12" width="26" height="12"><rect x="0.75" y="0.75" width="21.5" height="10.5" rx="3.2" fill="none" stroke="currentColor" strokeWidth="1.2" /><rect x="2.6" y="2.6" width="17.8" height="6.8" rx="1.8" /><rect x="23.6" y="4" width="2" height="4" rx="1" /></svg>
      </span>
    </div>
  );
}

function BatteryCard({ data, loading }) {
  const level = levelOf(data);
  const percent = data ? data.battery_percent : 0;
  const shown = useCountUp(percent);
  const line = data ? data.recharge_at_percent : 33;
  const { label, advice } = LEVELS[level];
  const alone = data && data.interaction_count === 0 ? "No interactions counted." : "";

  const shift = data ? data.personality_adjustment || 0 : 0;
  const who = data && { introvert: "an introvert", extrovert: "an extrovert" }[data.personality];
  const personal = who && Math.abs(shift) >= 0.05
    ? `Includes ${shift > 0 ? "+" : "−"}${Math.abs(shift).toFixed(1)} fatigue for ${who} with ` +
      `${data.social_hours.toFixed(1)} h of social time.`
    : "";

  return (
    <section className={`battery-card level-${level}`} aria-live="polite">
      <p className="eyebrow">Your social battery</p>
      <p className="percent">
        <span className="number">{data ? shown : "--"}</span><span className="sign">%</span>
      </p>
      <p className="state"><span className="dot" aria-hidden="true" />{loading ? "Measuring…" : label}</p>

      <div className="battery" role="img"
           aria-label={data ? `Battery at ${percent} percent. Recharge at ${line} percent or less.` : "Battery not measured yet"}>
        <div className="battery-body">
          <div className="battery-track">
            <div className="battery-fill" style={{ width: `${data ? Math.max(percent, 3) : 0}%` }} />
            <div className="battery-line" style={{ left: `${line}%` }} />
          </div>
        </div>
        <div className="battery-cap" />
      </div>
      <p className="scale" aria-hidden="true">
        <span>0%</span>
        <span className="scale-line" style={{ left: `${line}%` }}>recharge at {line}%</span>
        <span>100%</span>
      </p>

      <p className="advice">{advice}</p>
      {data && (
        <p className="detail">
          Estimated fatigue {data.predicted_fatigue.toFixed(1)} / 10. {alone} {personal} Experimental: the model learned from simulated days.
        </p>
      )}
    </section>
  );
}

function Segmented({ name, legend, options, value, onChange }) {
  return (
    <fieldset className="segmented">
      <legend>{legend}</legend>
      <div className="segments" style={{ gridTemplateColumns: `repeat(${options.length}, 1fr)` }}>
        {options.map(([option, label]) => (
          <label key={option} className={String(value) === String(option) ? "on" : ""}>
            <input type="radio" name={name} value={option} checked={String(value) === String(option)}
                   onChange={() => onChange(String(option))} />
            <span>{label}</span>
          </label>
        ))}
      </div>
    </fieldset>
  );
}

function Sample() {
  const [data, setData] = useState({ columns: [], rows: [] });
  const [status, setStatus] = useState("Loading…");

  useEffect(() => {
    let current = true;
    fetch("/api/sample")
      .then((response) => response.json().catch(() => ({})).then((loaded) => {
        if (!response.ok) throw new Error(loaded.error || `server answered ${response.status}`);
        return loaded;
      }))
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
    <section className="card sample-card">
      <h2>daily_fatigue sample</h2>
      <p className="card-note">The first rows of the team's logged ratings (10 = drained).</p>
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
  );
}

export default function App() {
  const nextId = useRef(1);
  const screen = useRef(null);
  const [rows, setRows] = useState([{ id: 0, type: DEFAULT_TYPE, minutes: "" }]);
  const [weekend, setWeekend] = useState(false);
  const [personality, setPersonality] = useState(savedPersonality);
  const [sleepHours, setSleepHours] = useState("");
  const [caffeineMg, setCaffeineMg] = useState("");
  const [stress, setStress] = useState("");
  const [flags, setFlags] = useState({ exercise: false, downtime: false, high_screen_time: false, long_commute: false });
  const [result, setResult] = useState(null);     // the last prediction from the backend
  const [loading, setLoading] = useState(false);
  const [problem, setProblem] = useState("");     // what stops the form, shown above the button

  function addRow() {
    setRows([...rows, { id: nextId.current++, type: DEFAULT_TYPE, minutes: "" }]);
  }

  function removeRow(id) {
    setRows(rows.filter((row) => row.id !== id));
  }

  function changeRow(id, field, value) {
    setRows(rows.map((row) => (row.id === id ? { ...row, [field]: value } : row)));
  }

  function changePersonality(value) {
    setPersonality(value);
    try { window.localStorage.setItem(PERSONALITY_KEY, value); } catch { /* private mode */ }
  }

  function submit(event) {
    event.preventDefault();
    const interactions = rows
      .filter((row) => row.minutes.trim() && Number(row.minutes) !== 0)
      .map((row) => ({ type: row.type, minutes: Number(row.minutes) }));
    if (personality === "") {
      setProblem("Choose whether you are more introverted or extroverted.");
      return;
    }
    if (sleepHours === "" || caffeineMg === "" || stress === "") {
      setProblem("Enter sleep, caffeine, and stress before checking.");
      return;
    }
    setProblem("");
    setLoading(true);
    fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        weekend, interactions, personality, sleep_hours: Number(sleepHours),
        caffeine_mg: Number(caffeineMg), stress_1to5: Number(stress), ...flags,
      }),
    })
      .then((response) => response.json().then((data) => {
        if (!response.ok) throw new Error(data.error || `server answered ${response.status}`);
        return data;
      }))
      .then((data) => {
        setResult(data);
        // The phone frame scrolls on a wide screen; the page itself scrolls on a real phone.
        screen.current?.scrollTo({ top: 0, behavior: "smooth" });
        window.scrollTo({ top: 0, behavior: "smooth" });
      })
      .catch((error) => setProblem(`Could not get a prediction: ${error.message}`))
      .finally(() => setLoading(false));
  }

  return (
    <div className="stage">
      <div className="phone">
        <div className="screen" ref={screen}>
          <StatusBar />
          <main>
            <header>
              <h1>Social Battery</h1>
              <p className="tagline">Know when to recharge</p>
            </header>

            <BatteryCard data={result} loading={loading} />

            <form id="day-form" onSubmit={submit} noValidate>
              <section className="card">
                <h2>Should I recharge today?</h2>
                <p className="card-note">
                  Add each interaction you had today and how long it lasted. Saw nobody? Leave the minutes blank,
                  enter 0, or delete the rows.
                </p>
                <p className="card-note interaction-note">
                  Texting and video calls count too: file them under Social, Work, or Academic,
                  whichever the conversation was.
                </p>
                <ul id="day-rows">
                  {rows.map((row) => (
                    <li key={row.id}>
                      <select aria-label="Interaction type" value={row.type}
                              onChange={(e) => changeRow(row.id, "type", e.target.value)}>
                        {INTERACTION_GROUPS.map((group) => (
                          <optgroup key={group.label} label={group.label}>
                            {group.types.map((type) => (
                              <option key={type} value={type}>{type}</option>
                            ))}
                          </optgroup>
                        ))}
                      </select>
                      <input type="number" inputMode="numeric" min="0" max="1440" step="1" placeholder="min"
                             aria-label="Minutes" value={row.minutes}
                             onChange={(e) => changeRow(row.id, "minutes", e.target.value)} />
                      <button type="button" className="remove-row" aria-label="Delete this interaction"
                              onClick={() => removeRow(row.id)}>×</button>
                    </li>
                  ))}
                </ul>
                {rows.length === 0 && <p className="no-rows">No interactions today.</p>}
                <button type="button" id="add-row" onClick={addRow}>
                  {rows.length ? "+ Add another interaction" : "+ Add an interaction"}
                </button>
                <label className="switch">
                  <span>It's a weekend day</span>
                  <input type="checkbox" id="weekend" checked={weekend}
                         onChange={(e) => setWeekend(e.target.checked)} />
                  <i aria-hidden="true" />
                </label>
              </section>

              <section className="card">
                <h2>About you</h2>
                <Segmented name="personality" legend="Are you more introverted or extroverted?"
                           options={PERSONALITIES} value={personality} onChange={changePersonality} />
                <p className="card-note">Social time counts a little more for introverts and a little less for extroverts: about 0.1 fatigue points per hour, from a published trial. Saved in this browser only.</p>
              </section>

              <section className="card">
                <h2>About your day</h2>
                <div className="pair">
                  <label>
                    Sleep last night
                    <span className="unit-field">
                      <input type="number" inputMode="decimal" min="0" max="24" step="0.1" placeholder="7.5"
                             value={sleepHours} onChange={(e) => setSleepHours(e.target.value)} />
                      <em>hours</em>
                    </span>
                  </label>
                  <label>
                    Caffeine today
                    <span className="unit-field">
                      <input type="number" inputMode="numeric" min="0" max="2000" step="1" placeholder="95"
                             value={caffeineMg} onChange={(e) => setCaffeineMg(e.target.value)} />
                      <em>mg</em>
                    </span>
                  </label>
                </div>
                <p className="card-note">A cup of coffee is about 95 mg.</p>
                <Segmented name="stress" legend="Stress (1 = low, 5 = high)"
                           options={[1, 2, 3, 4, 5].map((n) => [n, String(n)])} value={stress} onChange={setStress} />
                <div className="chips">
                  {FLAGS.map(([key, label]) => (
                    <label key={key} className={flags[key] ? "on" : ""}>
                      <input type="checkbox" checked={flags[key]}
                             onChange={(e) => setFlags({ ...flags, [key]: e.target.checked })} />
                      <span>{label}</span>
                    </label>
                  ))}
                </div>
              </section>

              <div className="cta">
                <p id="result" role="alert">{problem}</p>
                <button type="submit" disabled={loading}>{loading ? "Measuring…" : "Check my battery"}</button>
              </div>
            </form>

            <Sample />
          </main>
        </div>
        <span className="home-bar" aria-hidden="true" />
      </div>
    </div>
  );
}
