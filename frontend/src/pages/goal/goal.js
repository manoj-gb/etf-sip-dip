import { ApiError, api } from "../../api.js";
import { money, pct } from "../../format.js";
import { loginForm, mountShell, showError } from "../../shell.js";

const content = mountShell("goal");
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
    <form class="panel" id="goal-form">
      <h2>Goal projection</h2>
      <label class="field">Monthly amount (Rs)<input name="monthly" type="number" min="0" value="20000" required /></label>
      <label class="field">Years<input name="years" type="number" min="1" max="80" value="10" required /></label>
      <label class="field">Step-up % per year<input name="step" type="number" min="0" value="0" /></label>
      <label class="field">Target corpus (Rs, optional)<input name="target" type="number" min="0" value="30000000" /></label>
      <label class="field">CAGR scenarios<input name="cagr" value="0.12, 0.18, 0.25, 0.40" required /></label>
      <button class="primary" type="submit">Project</button>
      <p id="goal-error" class="down" role="alert"></p>
    </form>
    <div id="goal-out"></div>`;
  content.querySelector("#goal-form").addEventListener("submit", onSubmit);
}

async function onSubmit(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const error = form.querySelector("#goal-error");
  error.textContent = "";
  const data = new FormData(form);
  const scenarios = String(data.get("cagr"))
    .split(",")
    .map((item) => Number(item.trim()))
    .filter((item) => Number.isFinite(item));
  const target = String(data.get("target") || "").trim();
  try {
    const body = await api.project({
      monthly_inr: Number(data.get("monthly")),
      years: Number(data.get("years")),
      cagr_scenarios: scenarios,
      step_up_pct_per_year: Number(data.get("step") || 0),
      target_corpus_inr: target ? Number(target) : null,
    });
    draw(body);
  } catch (err) {
    error.textContent = err.detail || err.message;
  }
}

function draw(body) {
  const out = content.querySelector("#goal-out");
  const rows = body.scenarios
    .map((row) => {
      const curve = row.curve.map((point) => point.corpus_inr);
      const max = Math.max(...curve, 1);
      const bars = curve
        .filter((_, index) => index % 12 === 11 || index === curve.length - 1)
        .map((value) => `<span class="bar" style="height:${Math.max(4, (value / max) * 80)}px" title="${money(value)}"></span>`)
        .join("");
      return `<tr>
        <td>${pct(row.cagr * 100)}</td>
        <td>${money(row.corpus_inr)}</td>
        <td>${money(row.after_tax.corpus_inr)}</td>
        <td>${money(row.after_tax.tax_inr)}</td>
        <td><span class="bars">${bars}</span></td>
      </tr>`;
    })
    .join("");
  const required = body.required_cagr_for_target == null ? "n/a" : pct(body.required_cagr_for_target * 100);
  const requiredAfter = body.required_cagr_after_tax_for_target == null ? "n/a" : pct(body.required_cagr_after_tax_for_target * 100);
  out.innerHTML = `
    <p class="disclaimer">${body.disclaimer}</p>
    <div class="metrics">
      <div class="stat"><div class="k">Invested</div><div class="v">${money(body.invested_inr)}</div></div>
      <div class="stat"><div class="k">CAGR for target, pre-tax</div><div class="v">${required}</div></div>
      <div class="stat"><div class="k">CAGR for target, after tax</div><div class="v">${requiredAfter}</div></div>
    </div>
    <section class="panel">
      <h2>Scenarios</h2>
      <div class="table-wrap"><table>
        <thead><tr><th>CAGR</th><th>Pre-tax</th><th>After tax</th><th>Tax</th><th>Curve</th></tr></thead>
        <tbody>${rows}</tbody>
      </table></div>
    </section>`;
}
