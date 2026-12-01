// The page's behavior: load the sample table, and run the model when the user asks.

function addRow(table, cells, tag) {
  const tr = table.insertRow();
  for (const value of cells) {
    const cell = document.createElement(tag);
    cell.textContent = value;
    tr.appendChild(cell);
  }
}

function getJson(url) {
  return fetch(url).then((response) => {
    if (!response.ok) throw new Error(`server answered ${response.status}`);
    return response.json();
  });
}

// The daily_fatigue sample.
const table = document.getElementById("sample");
const status = document.getElementById("status");

getJson("/api/sample")
  .then((data) => {
    addRow(table, data.columns, "th");
    data.rows.forEach((row) => addRow(table, row, "td"));
    status.textContent = data.rows.length ? "" : "The table is empty.";
  })
  .catch((error) => {
    status.textContent = `Could not load the sample: ${error.message}`;
  });

// The model, on the user's action: enter a day, click the button, see the decision.
const TYPES = ["Friend", "Family", "Lecture", "Study", "Group Work", "Teacher",
               "Work Meeting", "Class Discussion"];
const dayRows = document.getElementById("day-rows");
const result = document.getElementById("result");

function addInteractionRow() {
  const tr = dayRows.insertRow();
  const select = document.createElement("select");
  for (const type of TYPES) select.add(new Option(type, type));
  const minutes = document.createElement("input");
  Object.assign(minutes, { type: "number", min: 1, max: 1440, step: 1, placeholder: "e.g. 60" });
  tr.insertCell().appendChild(select);
  tr.insertCell().appendChild(minutes);
}

addInteractionRow();
document.getElementById("add-row").addEventListener("click", addInteractionRow);

document.getElementById("day-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const interactions = [];
  for (const tr of Array.from(dayRows.rows).slice(1)) {
    const minutes = tr.querySelector("input").value.trim();
    if (minutes) interactions.push({ type: tr.querySelector("select").value, minutes: Number(minutes) });
  }
  if (!interactions.length) {
    result.textContent = "Enter the minutes for at least one interaction.";
    return;
  }
  result.textContent = "Asking the model…";
  fetch("/api/predict", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ weekend: document.getElementById("weekend").checked, interactions }),
  })
    .then((response) => response.json().then((data) => {
      if (!response.ok) throw new Error(data.error || `server answered ${response.status}`);
      return data;
    }))
    .then((data) => {
      const advice = data.decision === "nudge"
        ? "Your battery is low: block some recharge time today."
        : "You're fine: no nudge today.";
      const range = data.predicted_fatigue > 10 || data.predicted_fatigue < 1
        ? " (outside 1–10: the model was fit on only 8 days, so days unlike those can land off the scale)"
        : "";
      result.textContent = `Predicted fatigue: ${data.predicted_fatigue.toFixed(1)}${range}. ` +
        `Nudge at ${data.tired_at} or more. ${advice}`;
    })
    .catch((error) => {
      result.textContent = `Could not get a prediction: ${error.message}`;
    });
});
