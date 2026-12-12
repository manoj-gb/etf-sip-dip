import { ApiError, api } from "../../api.js";
import { loginForm, mountShell, showError } from "../../shell.js";

const content = mountShell("lab");
let selected = "";
let modes = {};
let chartScope = "live_30d";
let matrixScope = "walk_forward";
boot();

async function boot() {
  content.replaceChildren();
  try {
    await api.leaderboard();
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      content.append(loginForm(boot));
      return;
    }
    showError(content, err, boot);
    return;
  }
  await render();
}

async function render() {
  const [rows, config] = await Promise.all([api.leaderboard("walk_forward"), api.config()]);
  let drift = { flags: [] };
  try {
    drift = await api.drift();
  } catch (_err) {
    drift = { flags: [] };
  }
  modes = (config.ml && config.ml.mode_per_model) || {};
  const names = (config.ml && config.ml.enabled_models) || Object.keys(modes);
  content.replaceChildren();
  const note = document.createElement("p");
  note.textContent = "Walk-forward";
  const button = document.createElement("button");
  button.type = "button";
  button.className = "primary";
  button.textContent = "Run walk-forward";
  const status = document.createElement("p");
  status.id = "run-status";
  button.addEventListener("click", () => run(button, status));
  const chips = document.createElement("div");
  chips.className = "chips";
  chips.id = "models";
  for (const name of names) {
    const chip = document.createElement("button");
    chip.type = "button";
    chip.dataset.model = name;
    chip.setAttribute("aria-pressed", name === selected ? "true" : "false");
    chip.textContent = `${name} · ${modes[name] || "shadow"}`;
    chip.addEventListener("click", () => {
      selected = name;
      render();
    });
    chips.append(chip);
  }
  content.append(note, button, status, chips);
  const flags = (drift && drift.flags) || [];
  if (flags.length) {
    const driftNote = document.createElement("p");
    driftNote.id = "drift";
    driftNote.textContent = flags
      .map((flag) => `${flag.feature} PSI ${Number(flag.psi).toFixed(3)}`)
      .join(". ");
    content.append(driftNote);
  }
  if (!rows.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "No walk-forward results yet.";
    content.append(empty);
  } else {
    const wrap = document.createElement("div");
    wrap.className = "table-wrap";
    wrap.innerHTML = `<table>
      <thead><tr>
        <th class="left">Model</th><th class="left">Mode</th>
        <th>Acc</th><th>Prec</th><th>Recall</th><th>F1</th><th>AUC</th><th>Brier</th><th>n</th>
      </tr></thead>
      <tbody>${rows.map((row) => `<tr class="${row.model === selected ? "selected" : ""}">
        <td class="left"><button type="button" data-model="${escapeHtml(row.model)}">${escapeHtml(row.model)}</button></td>
        <td class="left">${escapeHtml(row.mode)}</td>
        <td>${num(row.accuracy)}</td>
        <td>${num(row.precision)}</td>
        <td>${num(row.recall)}</td>
        <td>${num(row.f1)}</td>
        <td>${num(row.roc_auc)}</td>
        <td>${num(row.brier)}</td>
        <td>${row.n}</td>
      </tr>`).join("")}</tbody></table>`;
    wrap.querySelectorAll("[data-model]").forEach((item) => {
      item.addEventListener("click", () => {
        selected = item.dataset.model;
        render();
      });
    });
    content.append(wrap);
  }
  const detail = document.createElement("div");
  detail.id = "detail";
  content.append(detail);
  await showDetail(detail);
}

async function showDetail(detail) {
  if (!selected) {
    detail.innerHTML = `<p class="empty">Select a model to see its rolling chart, confusion matrix, and calibration.</p>`;
    return;
  }
  let metrics = null;
  let history = [];
  let predictions = [];
  try {
    [history, predictions] = await Promise.all([
      api.metricHistory(selected, "f1", chartScope),
      api.predictions(selected),
    ]);
    try {
      metrics = await api.modelMetrics(selected, matrixScope);
    } catch (err) {
      if (!(err instanceof ApiError) || err.status !== 404) throw err;
    }
  } catch (err) {
    showError(detail, err, () => showDetail(detail));
    return;
  }
  detail.innerHTML = `<div class="detail-grid">
      <section class="panel">
        <h2>F1 history</h2>
        <div class="chips">
          <button type="button" data-chart="live_30d" aria-pressed="${chartScope === "live_30d"}">30d</button>
          <button type="button" data-chart="live_90d" aria-pressed="${chartScope === "live_90d"}">90d</button>
        </div>
        <svg class="chart" id="history" role="img" aria-label="Rolling F1"></svg>
      </section>
      <section class="panel">
        <h2>Confusion</h2>
        <label class="field">Scope
          <select id="matrix-scope">
            <option value="walk_forward">Walk-forward</option>
            <option value="live_30d">Live 30d</option>
            <option value="live_90d">Live 90d</option>
            <option value="live_all">Live all</option>
          </select>
        </label>
        <div id="confusion"></div>
        <h2>Calibration</h2>
        <div id="calibration"></div>
      </section>
    </div>
    <section class="panel">
      <h2>Predictions</h2>
      <div id="predictions"></div>
    </section>`;
  detail.querySelector("#matrix-scope").value = matrixScope;
  detail.querySelector("#matrix-scope").addEventListener("change", (event) => {
    matrixScope = event.target.value;
    showDetail(detail);
  });
  detail.querySelectorAll("[data-chart]").forEach((item) => {
    item.addEventListener("click", () => {
      chartScope = item.dataset.chart;
      showDetail(detail);
    });
  });
  drawHistory(detail.querySelector("#history"), history);
  detail.querySelector("#confusion").innerHTML = confusionTable(metrics);
  detail.querySelector("#calibration").innerHTML = calibrationTable(metrics);
  detail.querySelector("#predictions").innerHTML = predictionTable(predictions);
  const explainBox = document.createElement("div");
  explainBox.id = "explain";
  detail.querySelector("#predictions").append(explainBox);
  detail.querySelectorAll("[data-explain]").forEach((button) => {
    button.addEventListener("click", () => showExplain(explainBox, button.dataset.explain));
  });
  const promo = document.createElement("section");
  promo.className = "panel";
  promo.innerHTML = `<h2>Promotion</h2><p id="eligibility">Checking eligibility…</p>`;
  const actions = document.createElement("div");
  actions.className = "chips";
  const promote = document.createElement("button");
  promote.type = "button";
  promote.className = "primary";
  promote.id = "promote";
  promote.textContent = "Promote";
  promote.disabled = true;
  const demote = document.createElement("button");
  demote.type = "button";
  demote.id = "demote";
  demote.textContent = "Demote";
  demote.disabled = modes[selected] !== "gating";
  actions.append(promote, demote);
  promo.append(actions);
  detail.prepend(promo);
  const ticket = {};
  detail._ticket = ticket;
  promote.addEventListener("click", () => changeMode(detail, "gating", "promote from the lab"));
  demote.addEventListener("click", () => changeMode(detail, "shadow", "demote from the lab"));
  try {
    const evidence = await api.eligibility(selected);
    if (detail._ticket !== ticket) return;
    const box = detail.querySelector("#eligibility");
    box.textContent = evidence.eligible
      ? `Eligible on ${evidence.metric}.`
      : `${evidence.reasons.join(". ")}.`;
    promote.disabled = !evidence.eligible;
  } catch (err) {
    if (detail._ticket !== ticket) return;
    detail.querySelector("#eligibility").textContent = String((err && err.detail) || err.message);
  }
}

async function changeMode(detail, mode, reason) {
  try {
    await api.setMode(selected, mode, reason);
    await render();
  } catch (err) {
    const reasons = err.detail && err.detail.reasons;
    const box = detail.querySelector("#eligibility");
    if (box) box.textContent = reasons ? reasons.join(" ") : String(err.detail || err.message);
  }
}

function drawHistory(svg, rows) {
  svg.replaceChildren();
  const points = rows.filter((row) => row.value != null);
  if (points.length < 1) {
    svg.insertAdjacentHTML("beforeend", `<text x="16" y="40" fill="#787b86">No live metrics yet.</text>`);
    return;
  }
  const width = 640;
  const height = 180;
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  const values = points.map((row) => Number(row.value));
  const max = Math.max(...values, 1);
  const min = Math.min(...values, 0);
  const span = max - min || 1;
  const step = points.length === 1 ? 0 : width / (points.length - 1);
  const y = (value) => 12 + ((max - value) / span) * (height - 24);
  const coords = values.map((value, index) => `${index * step},${y(value)}`).join(" ");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
  path.setAttribute("points", coords);
  path.setAttribute("fill", "none");
  path.setAttribute("stroke", "#2962ff");
  path.setAttribute("stroke-width", "1.5");
  svg.append(path);
}

function confusionTable(metrics) {
  const matrix = metrics && metrics.confusion;
  if (!matrix) return `<p class="empty">No confusion matrix for this scope.</p>`;
  return `<table>
    <thead><tr><th></th><th>Pred down</th><th>Pred up</th></tr></thead>
    <tbody>
      <tr><td class="left">Actual down</td><td>${matrix[0][0]}</td><td>${matrix[0][1]}</td></tr>
      <tr><td class="left">Actual up</td><td>${matrix[1][0]}</td><td>${matrix[1][1]}</td></tr>
    </tbody></table>`;
}

function calibrationTable(metrics) {
  const bins = metrics && metrics.calibration;
  if (!bins || !bins.length) return `<p class="empty">No calibration for this scope.</p>`;
  return `<table>
    <thead><tr><th class="left">Bin</th><th>Predicted</th><th>Actual</th><th>n</th></tr></thead>
    <tbody>${bins.map((bin) => `<tr>
      <td class="left">${num(bin.lower)}–${num(bin.upper)}</td>
      <td>${num(bin.mean_predicted)}</td>
      <td>${num(bin.fraction_positive)}</td>
      <td>${bin.count}</td>
    </tr>`).join("")}</tbody></table>`;
}

function predictionTable(rows) {
  if (!rows.length) return `<p class="empty">No predictions yet.</p>`;
  return `<div class="table-wrap"><table>
    <thead><tr>
      <th class="left">Date</th><th class="left">ETF</th><th class="left">Label</th><th>P(up)</th><th class="left">Actual</th><th class="left">Correct</th><th></th>
    </tr></thead>
    <tbody>${rows.map((row) => `<tr>
      <td class="left">${escapeHtml(row.as_of)}</td>
      <td class="left">${escapeHtml(row.symbol)}</td>
      <td class="left">${escapeHtml(row.label)}</td>
      <td>${num(row.p_up)}</td>
      <td class="left">${row.outcome ? (row.outcome.actual_up ? "up" : "down") : "—"}</td>
      <td class="left">${correctText(row)}</td>
      <td><button type="button" data-explain="${escapeHtml(row.id)}">Explain</button></td>
    </tr>`).join("")}</tbody></table></div>`;
}

async function showExplain(box, id) {
  box.textContent = "Loading explanation…";
  try {
    const body = await api.explain(id);
    box.replaceChildren();
    if (body.method === "state") {
      const probs = body.probabilities || {};
      const line = document.createElement("p");
      line.textContent = `Jev up ${num(probs.up)}, flat ${num(probs.flat)}, down ${num(probs.down)}.`;
      box.append(line);
      const state = document.createElement("p");
      const parts = Object.entries(body.state || {}).map(([name, value]) => `${name} ${num(value)}`);
      state.textContent = parts.length ? parts.join(". ") : "No state stored.";
      box.append(state);
      return;
    }
    if (!body.contributions || !body.contributions.length) {
      box.textContent = "No feature contributions for this prediction.";
      return;
    }
    const table = document.createElement("table");
    table.innerHTML = `<thead><tr><th class="left">Feature</th><th>Value</th><th>Contribution</th></tr></thead>`;
    const tbody = document.createElement("tbody");
    for (const row of body.contributions) {
      const line = document.createElement("tr");
      line.innerHTML = `<td class="left">${escapeHtml(row.feature)}</td><td>${num(row.value)}</td><td>${num(row.contribution)}</td>`;
      tbody.append(line);
    }
    table.append(tbody);
    box.append(table);
  } catch (err) {
    box.textContent = String((err && err.detail) || err.message);
  }
}

function correctText(row) {
  if (!row.outcome || row.outcome.correct == null) return "—";
  return row.outcome.correct ? "yes" : "no";
}

async function run(button, status) {
  button.disabled = true;
  status.textContent = "Running…";
  try {
    await api.startRun({ kind: "walk_forward" });
    await render();
  } catch (err) {
    status.textContent = String(err.detail || err.message);
    button.disabled = false;
  }
}

function num(value) {
  return value == null ? "—" : Number(value).toFixed(3);
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[char]);
}
