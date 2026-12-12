import { api } from "./api.js";
import { istNow, marketStatus } from "./format.js";

const NAV = [
  ["/", "Screener", "screener"],
  ["/sip", "SIP Plan", "sip"],
  ["/journal", "Journal", "journal"],
  ["/ledger", "Ledger", "ledger"],
  ["/lab", "Model Lab", "lab"],
  ["/backtests", "Backtests", "backtests"],
  ["/goal", "Goal", "goal"],
];
const LATER = ["Overview", "Strategy Lab", "Settings"];
const TITLES = {
  screener: "Screener",
  detail: "ETF",
  sip: "SIP Plan",
  journal: "Journal",
  ledger: "Ledger",
  lab: "Model Lab",
  backtests: "Backtests",
  goal: "Goal",
};

export function mountShell(active) {
  const app = document.querySelector("#app");
  app.innerHTML = `
    <div class="app">
      <nav class="rail" aria-label="Primary">
        <div class="brand">INSIDER</div>
        ${NAV.map(([href, name, key]) => `<a href="${href}" ${active === key ? 'aria-current="page"' : ""}>${name}</a>`).join("")}
        ${LATER.map((name) => `<span class="nav-later" title="Not built yet">${name}</span>`).join("")}
      </nav>
      <div class="main">
        <header class="top">
          <h1>${TITLES[active] || "INSIDER"}</h1>
          <span class="spacer"></span>
          <span class="badge" id="mode">PAPER</span>
          <span class="badge" id="market"></span>
          <span class="clock" id="clock"></span>
        </header>
        <div class="content" id="content"></div>
      </div>
    </div>`;
  tick();
  setInterval(tick, 30000);
  api.config().then((cfg) => {
    const mode = cfg.risk && cfg.risk.mode === "live" ? "LIVE" : "PAPER";
    const badge = document.querySelector("#mode");
    badge.textContent = mode;
    badge.classList.toggle("live", mode === "LIVE");
    badge.classList.toggle("paper", mode === "PAPER");
  }).catch(() => {});
  return document.querySelector("#content");
}

function tick() {
  document.querySelector("#clock").textContent = istNow() + " IST";
  document.querySelector("#market").textContent = marketStatus();
}

export function loginForm(onSubmit) {
  const box = document.createElement("form");
  box.className = "panel login";
  box.innerHTML = `
    <h2>Sign in</h2>
    <label class="field">Password<input type="password" name="password" autocomplete="current-password" required /></label>
    <button class="primary" type="submit">Log in</button>
    <p id="login-error" class="down" role="alert"></p>`;
  box.addEventListener("submit", async (event) => {
    event.preventDefault();
    const error = box.querySelector("#login-error");
    error.textContent = "";
    try {
      await api.login(new FormData(box).get("password"));
      onSubmit();
    } catch (err) {
      error.textContent = err.status === 401 ? "Password does not match." : err.message;
    }
  });
  return box;
}

export function showError(parent, err, retry) {
  const node = document.createElement("div");
  node.className = "error";
  node.innerHTML = `<p>Could not load this view.</p><p>${escapeHtml(String(err.detail || err.message))}</p>`;
  if (err.correlationId) {
    const id = document.createElement("p");
    id.textContent = "Reference " + err.correlationId;
    node.append(id);
  }
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = "Retry";
  button.addEventListener("click", retry);
  node.append(button);
  parent.append(node);
}

function escapeHtml(value) {
  return value.replace(/[&<>"]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[char]);
}
