// Ask the Flask backend for the sample, then draw it as a table.
const table = document.getElementById("sample");
const status = document.getElementById("status");

function addRow(cells, tag) {
  const tr = table.insertRow();
  for (const value of cells) {
    const cell = document.createElement(tag);
    cell.textContent = value;
    tr.appendChild(cell);
  }
}

fetch("/api/sample")
  .then((response) => {
    if (!response.ok) throw new Error(`server answered ${response.status}`);
    return response.json();
  })
  .then((data) => {
    addRow(data.columns, "th");
    data.rows.forEach((row) => addRow(row, "td"));
    status.textContent = data.rows.length ? "" : "The table is empty.";
  })
  .catch((error) => {
    status.textContent = `Could not load the sample: ${error.message}`;
  });
