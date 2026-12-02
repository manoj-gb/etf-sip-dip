import { ApiError, api } from "../../api.js";
import { metricCell, signedClass } from "../../format.js";
import { loginForm, mountShell, showError } from "../../shell.js";

const CATEGORIES = ["EQUITY", "DEBT", "COMMODITY", "GLOBAL INDICES"];
const COLUMNS = [
  { key: "aum_inr", label: "AUM", unit: "inr" },
  { key: "expense_ratio_pct", label: "ER%", unit: "pct" },
  { key: "tracking_error", label: "TE%", unit: "pct" },
  { key: "premium_pct", label: "Prem%", unit: "pct" },
  { key: "return_1m", label: "1M", unit: "pct" },
  { key: "return_1y", label: "1Y", unit: "pct" },
  { key: "cagr_5y", label: "5Y", unit: "pct" },
  { key: "vol", label: "Vol", unit: "pct" },
];
const RANGE_FILTERS = [
  { key: "aum_inr", label: "AUM (Rs)", side: "min" },
  { key: "expense_ratio_pct", label: "Expense ratio % max", side: "max" },
  { key: "tracking_error", label: "Tracking error % max", side: "max" },
  { key: "premium_pct", label: "Premium % max", side: "max" },
  { key: "avg_traded_value_3m", label: "Traded value 3M min", side: "min" },
  { key: "return_1y", label: "1Y return % min", side: "min" },
  { key: "vol", label: "Volatility % max", side: "max" },
  { key: "dist_sma_200", label: "Distance from SMA 200 min", side: "min" },
];

const state = {
  categories: new Set(),
  search: "",
  bounds: {},
  sort: { metric: "aum_inr", dir: "desc" },
  page: 1,
  selected: new Set(),
  includeInactive: false,
};

const content = mountShell("screener");
boot();

async function boot() {
  content.replaceChildren();
  try {
    await api.screens();
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      content.append(loginForm(boot));
      return;
    }
    showError(content, err, boot);
    return;
  }
  render();
  await refresh();
}

function body() {
  const filters = RANGE_FILTERS.flatMap((item) => {
    const raw = state.bounds[item.key];
    if (raw === undefined || raw === "") return [];
    const number = Number(raw);
    if (!Number.isFinite(number)) return [];
    return [{ metric: item.key, [item.side]: number }];
  });
  return {
    categories: [...state.categories],
    search: state.search,
    include_inactive: state.includeInactive,
    filters,
    sort: state.sort,
    page: state.page,
    page_size: 50,
  };
}

function render() {
  content.innerHTML = `
    <div id="banner"></div>
    <div class="presets" id="presets"></div>
    <div class="toolbar">
      <div class="chips" id="categories"></div>
      <label class="field" style="min-width:180px">Search
        <input id="search" type="search" placeholder="Symbol or index name" />
      </label>
      <label class="field">Inactive
        <input id="inactive" type="checkbox" />
      </label>
      <button type="button" id="save">Save</button>
      <button type="button" id="csv">CSV</button>
    </div>
    <div class="layout">
      <aside class="panel" id="filters"><h2>Filters</h2></aside>
      <section>
        <div class="toolbar">
          <button type="button" id="compare" class="primary" disabled>Compare (up to 4)</button>
          <button type="button" id="add-basket" disabled>Add to SIP basket</button>
          <span id="count"></span>
        </div>
        <div id="compare-panel"></div>
        <div class="panel table-wrap" id="table"></div>
        <div class="toolbar">
          <button type="button" id="prev">Previous</button>
          <span id="page"></span>
          <button type="button" id="next">Next</button>
        </div>
      </section>
    </div>`;
  const cats = content.querySelector("#categories");
  for (const name of CATEGORIES) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "chip";
    button.textContent = name;
    button.setAttribute("aria-pressed", "false");
    button.addEventListener("click", () => {
      if (state.categories.has(name)) state.categories.delete(name);
      else state.categories.add(name);
      button.setAttribute("aria-pressed", String(state.categories.has(name)));
      state.page = 1;
      refresh();
    });
    cats.append(button);
  }
  const filters = content.querySelector("#filters");
  for (const item of RANGE_FILTERS) {
    const label = document.createElement("label");
    label.className = "field";
    label.textContent = item.label;
    const input = document.createElement("input");
    input.inputMode = "decimal";
    input.addEventListener("change", () => {
      state.bounds[item.key] = input.value.trim();
      state.page = 1;
      refresh();
    });
    label.append(input);
    filters.append(label);
  }
  content.querySelector("#search").addEventListener("change", (event) => {
    state.search = event.target.value.trim();
    state.page = 1;
    refresh();
  });
  content.querySelector("#inactive").addEventListener("change", (event) => {
    state.includeInactive = event.target.checked;
    state.page = 1;
    refresh();
  });
  content.querySelector("#save").addEventListener("click", saveScreen);
  content.querySelector("#csv").addEventListener("click", downloadCsv);
  content.querySelector("#compare").addEventListener("click", runCompare);
  content.querySelector("#add-basket").addEventListener("click", addSelected);
  content.querySelector("#prev").addEventListener("click", () => {
    state.page = Math.max(1, state.page - 1);
    refresh();
  });
  content.querySelector("#next").addEventListener("click", () => {
    state.page += 1;
    refresh();
  });
  content.querySelector("#search").value = state.search;
  content.querySelector("#inactive").checked = state.includeInactive;
  for (const button of content.querySelectorAll("#categories .chip")) {
    button.setAttribute("aria-pressed", String(state.categories.has(button.textContent)));
  }
  for (const input of content.querySelectorAll("#filters input")) {
    const label = input.parentElement.firstChild.textContent;
    const match = RANGE_FILTERS.find((item) => label.startsWith(item.label));
    if (match && state.bounds[match.key] !== undefined) input.value = state.bounds[match.key];
  }
  loadPresets();
}

async function loadPresets() {
  const row = content.querySelector("#presets");
  const payload = await api.screens();
  for (const screen of payload.items.filter((item) => item.is_preset)) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "chip";
    button.textContent = screen.name;
    button.addEventListener("click", () => applyPreset(screen));
    row.append(button);
  }
}

function applyPreset(screen) {
  const filters = screen.filters || {};
  state.categories = new Set(filters.categories || []);
  state.search = filters.search || "";
  state.bounds = {};
  for (const item of filters.filters || []) {
    state.bounds[item.metric] = item.max ?? item.min ?? "";
  }
  if (screen.sort) state.sort = screen.sort;
  state.page = 1;
  render();
  refresh();
}

async function refresh() {
  const host = content.querySelector("#table");
  if (!host) return;
  host.innerHTML = `<div class="skeleton" style="height:32px;margin:8px"></div>`.repeat(8);
  try {
    const page = await api.screen(body());
    paint(page);
  } catch (err) {
    host.replaceChildren();
    if (err instanceof ApiError && err.status === 401) {
      content.replaceChildren(loginForm(boot));
      return;
    }
    showError(host, err, refresh);
  }
}

function paint(page) {
  const banner = content.querySelector("#banner");
  banner.innerHTML = page.stale
    ? `<div class="banner" role="status">Metrics are stale. Last refresh ${page.last_refresh || "never"}.</div>`
    : "";
  content.querySelector("#count").textContent = page.total + " ETFs";
  content.querySelector("#page").textContent = "Page " + state.page;
  const host = content.querySelector("#table");
  if (page.items.length === 0) {
    host.innerHTML = `<div class="empty"><p>No ETFs match.</p><p>Relax filters.</p><div id="active-filters"></div></div>`;
    const chips = host.querySelector("#active-filters");
    for (const name of state.categories) chips.append(chip(name, () => { state.categories.delete(name); render(); refresh(); }));
    if (state.search) chips.append(chip("search: " + state.search, () => { state.search = ""; render(); refresh(); }));
    return;
  }
  const table = document.createElement("table");
  const head = document.createElement("tr");
  head.append(cell("th", ""));
  head.append(header("Name", null));
  head.append(header("Cat", null));
  for (const column of COLUMNS) head.append(header(column.label, column.key));
  const thead = document.createElement("thead");
  thead.append(head);
  table.append(thead);
  const bodyEl = document.createElement("tbody");
  for (const row of page.items) {
    const tr = document.createElement("tr");
    if (state.selected.has(row.symbol)) tr.classList.add("selected");
    const check = document.createElement("td");
    const box = document.createElement("input");
    box.type = "checkbox";
    box.checked = state.selected.has(row.symbol);
    box.setAttribute("aria-label", "Select " + row.symbol);
    box.addEventListener("change", () => toggle(row.symbol, box));
    check.append(box);
    tr.append(check);
    const name = document.createElement("td");
    name.className = "left";
    const link = document.createElement("a");
    link.className = "name-link";
    link.href = "/etf?symbol=" + encodeURIComponent(row.symbol);
    link.textContent = row.name || row.symbol;
    const sub = document.createElement("div");
    sub.textContent = row.symbol + (row.liquidity_warning ? " · thin" : "");
    if (row.liquidity_warning) sub.className = "warn-text";
    name.append(link, sub);
    tr.append(name);
    const category = document.createElement("td");
    category.className = "left";
    category.textContent = row.category;
    tr.append(category);
    for (const column of COLUMNS) {
      const shown = metricCell(row.metrics[column.key], column.unit);
      const td = document.createElement("td");
      td.className = "num " + (column.unit === "pct" ? signedClass(row.metrics[column.key] && row.metrics[column.key].value) : "");
      td.textContent = shown.text;
      td.title = shown.title;
      tr.append(td);
    }
    bodyEl.append(tr);
  }
  table.append(bodyEl);
  host.replaceChildren(table);
  const selectedCount = state.selected.size;
  content.querySelector("#compare").disabled = selectedCount < 2 || selectedCount > 4;
  content.querySelector("#add-basket").disabled = selectedCount === 0;
}

function header(label, metric) {
  const th = document.createElement("th");
  th.className = metric ? "num" : "left";
  if (!metric) {
    th.textContent = label;
    return th;
  }
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  const active = state.sort.metric === metric;
  button.setAttribute("aria-sort", active ? (state.sort.dir === "asc" ? "ascending" : "descending") : "none");
  button.addEventListener("click", () => {
    if (state.sort.metric === metric) state.sort.dir = state.sort.dir === "asc" ? "desc" : "asc";
    else state.sort = { metric, dir: "desc" };
    refresh();
  });
  th.append(button);
  return th;
}

function cell(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function chip(text, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "chip";
  button.textContent = text + " ×";
  button.addEventListener("click", onClick);
  return button;
}

function toggle(symbol, box) {
  if (box.checked) {
    if (state.selected.size >= 4) {
      box.checked = false;
      return;
    }
    state.selected.add(symbol);
  } else state.selected.delete(symbol);
  const count = state.selected.size;
  content.querySelector("#compare").disabled = count < 2 || count > 4;
  content.querySelector("#add-basket").disabled = count === 0;
}

async function runCompare() {
  const panel = content.querySelector("#compare-panel");
  panel.textContent = "Loading comparison…";
  try {
    const payload = await api.compare([...state.selected]);
    const table = document.createElement("table");
    for (const row of payload.items) {
      const tr = document.createElement("tr");
      for (const value of [row.symbol, row.category, metricCell(row.metrics.expense_ratio_pct, "pct").text, metricCell(row.metrics.tracking_error, "pct").text]) {
        const td = document.createElement("td");
        td.textContent = value;
        tr.append(td);
      }
      table.append(tr);
    }
    panel.replaceChildren(table);
  } catch (err) {
    panel.textContent = err.detail || err.message;
  }
}

async function addSelected() {
  const failures = [];
  for (const symbol of state.selected) {
    try {
      await api.basket(symbol);
    } catch (err) {
      failures.push(symbol + ": " + (err.detail || err.message));
    }
  }
  content.querySelector("#compare-panel").textContent = failures.length
    ? failures.join("; ")
    : "Added to the SIP basket draft with weight 0.";
}

async function saveScreen() {
  const name = window.prompt("Screen name");
  if (!name) return;
  try {
    await api.saveScreen({ name, filters: body(), sort: state.sort });
    await loadPresets();
  } catch (err) {
    window.alert(err.detail || err.message);
  }
}

async function downloadCsv() {
  const csv = await api.exportCsv(body());
  const blob = new Blob([csv], { type: "text/csv" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "etfs.csv";
  link.click();
  URL.revokeObjectURL(link.href);
}
