import { ApiError, api } from "../../api.js";
import { money, pct } from "../../format.js";
import { loginForm, mountShell, showError } from "../../shell.js";

const content = mountShell("backtests");
boot();

async function boot() {
  content.replaceChildren();
  try {
    await api.config();
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      content.append(loginForm(boot));
      return;
    }
    showError(content, err, boot);
    return;
  }
  renderForm();
}

function renderForm() {
  content.innerHTML = `
    <form class="panel" id="bt-form">
      <h2>Backtest</h2>
      <label class="field">ETFs and weights<input name="etfs" value="AAA:0.5, BBB:0.5" required /></label>
      <label class="field">From<input name="from" type="date" required /></label>
      <label class="field">To<input name="to" type="date" required /></label>
      <label class="field">Monthly budget (Rs)<input name="budget" type="number" min="0" value="10000" required /></label>
      <label class="field">Gating model (optional)<input name="model" placeholder="logreg" /></label>
      <button class="primary" type="submit">Run</button>
      <p id="bt-error" class="down" role="alert"></p>
    </form>
    <section class="panel" id="history"><h2>Rolling SIP check</h2><p class="empty">Run a backtest to load the strip for those symbols.</p></section>
    <div id="bt-out"></div>`;
  content.querySelector("#bt-form").addEventListener("submit", onSubmit);
}

function parseEtfs(raw) {
  return String(raw)
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const [symbol, weight] = part.split(":");
      return { symbol: symbol.trim(), weight: weight ? Number(weight) : 0 };
    });
}

async function onSubmit(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const error = form.querySelector("#bt-error");
  error.textContent = "";
  const data = new FormData(form);
  const etfs = parseEtfs(data.get("etfs"));
  try {
    const body = {
      etfs,
      date_from: data.get("from"),
      date_to: data.get("to"),
      monthly_budget_inr: Number(data.get("budget")),
    };
    const model = String(data.get("model") || "").trim();
    if (model) body.include_ml_gating_model = model;
    const started = await api.startBacktest(body);
    const run = await api.backtest(started.id);
    if (run.status === "failed") {
      error.textContent = run.error || "Backtest failed";
      return;
    }
    const symbols = etfs.map((leg) => leg.symbol).join(",");
    const history = await api.historyCheck(symbols);
    draw(run, history);
  } catch (err) {
    error.textContent = err.detail || err.message;
  }
}

function draw(run, history) {
  const out = content.querySelector("#bt-out");
  const rows = (run.results || [])
    .map((row) => {
      const metrics = row.metrics;
      const max = Math.max(...row.equity_curve.map((point) => point.value_inr), 1);
      const bars = row.equity_curve
        .filter((_, index) => index % 20 === 0)
        .map((point) => `<span class="bar" style="height:${Math.max(4, (point.value_inr / max) * 64)}px"></span>`)
        .join("");
      return `<tr>
        <td>${row.strategy}</td>
        <td>${rate(metrics.xirr)}</td>
        <td>${rate(metrics.max_drawdown)}</td>
        <td>${metrics.avg_cost_inr == null ? "n/a" : money(metrics.avg_cost_inr)}</td>
        <td>${metrics.buy_days}</td>
        <td>${money(metrics.charges_inr)}</td>
        <td><span class="bars">${bars}</span></td>
      </tr>`;
    })
    .join("");
  const dip = (run.results || []).find((row) => row.strategy === "dip_sip");
  const heat = (dip && dip.heatmap ? dip.heatmap : [])
    .map((cell) => `<span class="heat ${cell.buy ? "on" : ""}" title="${cell.date}"></span>`)
    .join("");
  const strip = (history.series || [])
    .map((row) => `${row.symbol}: ${rate(row.min)} / ${rate(row.median)} / ${rate(row.max)}`)
    .join(" · ");
  content.querySelector("#history").innerHTML = `
    <h2>Rolling ${history.window_years}y SIP XIRR</h2>
    <p>${strip || "No window completed."}${history.truncated ? " History is shorter than the window." : ""}</p>
    <p class="disclaimer">${history.disclaimer}</p>`;
  out.innerHTML = `
    <p class="disclaimer">${run.disclaimer}</p>
    <section class="panel">
      <h2>Comparison</h2>
      <div class="table-wrap"><table>
        <thead><tr><th>Strategy</th><th>XIRR</th><th>Max DD</th><th>Avg cost</th><th>Buy days</th><th>Charges</th><th>Equity</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
    </section>
    <section class="panel"><h2>Buy days</h2><div class="heat-row">${heat}</div></section>`;
}

function rate(value) {
  if (value == null || Number.isNaN(Number(value))) return "n/a";
  return pct(Number(value) * 100);
}
