// Ask the Flask backend for data, then draw it as tables.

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

// The model's output: predicted fatigue and the nudge decision for each day.
const nudgeTable = document.getElementById("nudges");
const nudgeStatus = document.getElementById("nudge-status");

getJson("/api/nudges")
  .then((data) => {
    nudgeStatus.textContent =
      `${data.nudges} of ${data.days_scored} days: nudge (predicted fatigue ${data.tired_at} or more).`;
    addRow(nudgeTable, ["user_id", "date", "interactions", "predicted fatigue", "decision"], "th");
    for (const day of data.days) {
      addRow(nudgeTable, [day.user_id, day.date, day.interaction_count,
                          day.predicted_fatigue.toFixed(2), day.decision], "td");
    }
  })
  .catch((error) => {
    nudgeStatus.textContent = `Could not load the model's output: ${error.message}`;
  });
