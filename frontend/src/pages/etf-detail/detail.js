import { ApiError, api } from "../../api.js";
import { metricCell, pct, signedClass } from "../../format.js";
import { loginForm, mountShell, showError } from "../../shell.js";

const KEYS = [
  ["aum_inr", "AUM", "inr"],
  ["expense_ratio_pct", "Expense ratio", "pct"],
  ["tracking_error", "Tracking error", "pct"],
  ["tracking_diff_1y", "Tracking difference 1Y", "pct"],
  ["sharpe", "Sharpe", "ratio"],
  ["max_dd", "Max drawdown", "pct"],
  ["beta", "Beta", "ratio"],
  ["week52_pos", "52-week position", "ratio"],
];
const TABS = {
  Returns: ["return_1d", "return_1w", "return_1m", "return_3m", "return_6m", "return_1y", "cagr_3y", "cagr_5y"],
  Risk: ["vol", "sharpe", "sortino", "beta", "alpha", "max_dd"],
  Liquidity: ["avg_traded_value_3m", "premium_pct", "aum_inr"],
  "Dip history": ["dip_freq_60d"],
};

const params = new URLSearchParams(location.search);
const symbol = params.get("symbol") || "";
const content = mountShell("detail");
let interval = "1d";
let tab = "Returns";
let detail;
let bars = [];

boot();

async function boot() {
  content.replaceChildren();
  if (!symbol) {
    content.innerHTML = `<div class="empty">Open an ETF from the screener.</div>`;
    return;
  }
  try {
    detail = await api.detail(symbol);
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      content.append(loginForm(boot));
      return;
    }
    if (err instanceof ApiError && err.status === 404) {
      content.innerHTML = `<div class="empty">No ETF named ${symbol}.</div>`;
      return;
    }
    showError(content, err, boot);
    return;
  }
  document.querySelector(".top h1").textContent = detail.symbol;
  render();
  await loadBars();
}

function render() {
  const day = detail.metrics.return_1d;
  const premium = metricCell(detail.metrics.premium_pct, "pct");
  content.innerHTML = `
    <p><a href="/">Screener</a></p>
    <header class="panel">
      <h2 style="text-transform:none;font-size:20px;color:var(--heading)">${escapeHtml(detail.name || detail.symbol)}</h2>
      <p>${escapeHtml(detail.symbol)} · ${escapeHtml(detail.category)} · ${escapeHtml(detail.underlying_index || "no index")}</p>
      <p class="${signedClass(day && day.value)}">Day change ${day && day.value !== null ? pct(day.value) : "n/a"}
        · Premium ${premium.text}
        ${detail.liquidity_warning ? " · thin liquidity" : ""}</p>
      <button type="button" class="primary" id="basket">Add to basket</button>
      <p id="basket-note"></p>
    </header>
    <div class="detail-grid" style="margin-top:16px">
      <section class="panel">
        <div class="tabs" id="ranges"></div>
        <svg class="chart" id="price" role="img" aria-label="Price chart"></svg>
        <table id="price-table"></table>
      </section>
      <section>
        <div class="metrics" id="stats"></div>
        <div class="panel" style="margin-top:12px">
          <h2>Fund</h2>
          <p>AMC ${escapeHtml(detail.amc || "n/a")}</p>
          <p>ISIN ${escapeHtml(detail.isin || "n/a")}</p>
          <p>Status ${escapeHtml(detail.status)}</p>
          <p>Holdings are not in the NSE or AMFI files we store.</p>
        </div>
      </section>
    </div>
    <section class="panel" style="margin-top:16px">
      <h2>Tracking versus ${escapeHtml(detail.underlying_index || "the index")}</h2>
      <svg class="chart" id="track" role="img" aria-label="Tracking difference"></svg>
    </section>
    <div class="tabs" id="tabs"></div>
    <div class="metrics" id="tab-body"></div>`;
  content.querySelector("#basket").addEventListener("click", async () => {
    const note = content.querySelector("#basket-note");
    try {
      await api.basket(symbol);
      note.textContent = "Added to the SIP basket draft with weight 0.";
    } catch (err) {
      note.textContent = err.detail || err.message;
    }
  });
  const ranges = content.querySelector("#ranges");
  for (const name of ["1D", "1W", "1M", "1Y", "5Y"]) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "tab";
    button.textContent = name;
    button.setAttribute("aria-selected", String((name === "1D" && interval === "1d") || (name === "1W" && interval === "1w") || (name === "1M" && interval === "1m")));
    button.addEventListener("click", () => {
      interval = name === "1W" ? "1w" : name === "1M" || name === "5Y" ? "1m" : "1d";
      loadBars(name);
    });
    ranges.append(button);
  }
  paintStats();
  const tabs = content.querySelector("#tabs");
  for (const name of Object.keys(TABS)) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "tab";
    button.textContent = name;
    button.setAttribute("aria-selected", String(name === tab));
    button.addEventListener("click", () => {
      tab = name;
      for (const peer of tabs.querySelectorAll("button")) peer.setAttribute("aria-selected", "false");
      button.setAttribute("aria-selected", "true");
      paintTab();
    });
    tabs.append(button);
  }
  paintTab();
  loadTracking();
}

function paintStats() {
  const host = content.querySelector("#stats");
  host.replaceChildren();
  for (const [key, label, unit] of KEYS) {
    const shown = metricCell(detail.metrics[key], unit);
    const card = document.createElement("div");
    card.className = "stat";
    card.innerHTML = `<div class="k">${label}</div><div class="v">${shown.text}</div>`;
    card.title = shown.title;
    host.append(card);
  }
}

function paintTab() {
  const host = content.querySelector("#tab-body");
  host.replaceChildren();
  for (const key of TABS[tab]) {
    const metric = detail.metrics[key];
    const unit = metric && metric.unit ? metric.unit : "pct";
    const shown = metricCell(metric, unit === "inr" ? "inr" : unit === "ratio" ? "ratio" : "pct");
    const card = document.createElement("div");
    card.className = "stat";
    card.innerHTML = `<div class="k">${key}</div><div class="v">${shown.text}</div>`;
    card.title = shown.title;
    host.append(card);
  }
  if (tab === "Dip history") {
    const note = document.createElement("p");
    note.textContent = "Dip frequency is the share of sessions whose close was below the previous close. The bars below mark those down days.";
    host.append(note);
    host.append(dipStrip(bars));
  }
}

async function loadBars(rangeName) {
  const payload = await api.bars(symbol, interval);
  bars = payload.items;
  if (rangeName === "1Y") bars = bars.slice(-252);
  if (rangeName === "5Y") bars = bars.slice(-60);
  drawCandles(content.querySelector("#price"), bars);
  const table = content.querySelector("#price-table");
  table.innerHTML = "<caption class='visually-hidden'>Price table</caption>";
  for (const bar of bars.slice(-8)) {
    const tr = document.createElement("tr");
    for (const value of [bar.date, bar.open, bar.high, bar.low, bar.close]) {
      const td = document.createElement("td");
      td.textContent = value;
      tr.append(td);
    }
    table.append(tr);
  }
  if (tab === "Dip history") paintTab();
}

function drawCandles(svg, rows) {
  svg.replaceChildren();
  if (rows.length === 0) {
    svg.insertAdjacentHTML("beforeend", `<text x="16" y="40" fill="#787b86">No prices yet.</text>`);
    return;
  }
  const width = 640;
  const height = 280;
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  const highs = rows.map((row) => Number(row.high));
  const lows = rows.map((row) => Number(row.low));
  const max = Math.max(...highs);
  const min = Math.min(...lows);
  const span = max - min || 1;
  const step = width / rows.length;
  const y = (price) => 16 + ((max - price) / span) * (height - 32);
  rows.forEach((row, index) => {
    const open = Number(row.open);
    const close = Number(row.close);
    const up = close >= open;
    const x = index * step + step / 2;
    const color = up ? "#089981" : "#f23645";
    line(svg, x, y(Number(row.high)), x, y(Number(row.low)), color);
    const top = y(Math.max(open, close));
    const body = Math.max(1, Math.abs(y(open) - y(close)));
    const rect = document.createElementNS("http://www.w3.org/2000/svg", "rect");
    rect.setAttribute("x", String(x - Math.max(1, step * 0.3)));
    rect.setAttribute("y", String(top));
    rect.setAttribute("width", String(Math.max(2, step * 0.6)));
    rect.setAttribute("height", String(body));
    rect.setAttribute("fill", color);
    svg.append(rect);
  });
  for (const [window, color] of [[10, "#2962ff"], [50, "#f59e0b"], [200, "#a78bfa"]]) {
    if (rows.length < window) continue;
    const points = [];
    for (let index = window - 1; index < rows.length; index += 1) {
      const slice = rows.slice(index - window + 1, index + 1);
      const avg = slice.reduce((sum, row) => sum + Number(row.close), 0) / window;
      points.push(`${index * step + step / 2},${y(avg)}`);
    }
    const path = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
    path.setAttribute("points", points.join(" "));
    path.setAttribute("fill", "none");
    path.setAttribute("stroke", color);
    path.setAttribute("stroke-width", "1.5");
    svg.append(path);
  }
}

function line(svg, x1, y1, x2, y2, color) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", "line");
  node.setAttribute("x1", String(x1));
  node.setAttribute("y1", String(y1));
  node.setAttribute("x2", String(x2));
  node.setAttribute("y2", String(y2));
  node.setAttribute("stroke", color);
  svg.append(node);
}

async function loadTracking() {
  const payload = await api.tracking(symbol);
  const svg = content.querySelector("#track");
  svg.replaceChildren();
  const rows = payload.items;
  if (rows.length < 2) {
    svg.insertAdjacentHTML("beforeend", `<text x="16" y="40" fill="#787b86">No index series for this ETF yet.</text>`);
    return;
  }
  const width = 640;
  const height = 180;
  svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
  const values = rows.map((row) => Number(row.tracking_diff_pct));
  const max = Math.max(...values, 0);
  const min = Math.min(...values, 0);
  const span = max - min || 1;
  const step = width / (rows.length - 1);
  const y = (value) => 12 + ((max - value) / span) * (height - 24);
  const points = values.map((value, index) => `${index * step},${y(value)}`).join(" ");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
  path.setAttribute("points", points);
  path.setAttribute("fill", "none");
  path.setAttribute("stroke", "#2962ff");
  path.setAttribute("stroke-width", "1.5");
  svg.append(path);
}

function dipStrip(rows) {
  const wrap = document.createElement("div");
  wrap.className = "chips";
  let previous = null;
  for (const row of rows) {
    const close = Number(row.close);
    if (previous !== null) {
      const down = close < previous;
      const mark = document.createElement("span");
      mark.className = "chip";
      mark.textContent = (down ? "↓ " : "↑ ") + row.date;
      mark.style.color = down ? "var(--down)" : "var(--up)";
      wrap.append(mark);
    }
    previous = close;
  }
  return wrap;
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[char]);
}
