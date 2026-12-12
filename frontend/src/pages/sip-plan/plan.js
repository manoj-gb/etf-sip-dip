import { ApiError, api } from "../../api.js";
import { money } from "../../format.js";
import { loginForm, mountShell, showError } from "../../shell.js";

const content = mountShell("sip");
boot();

async function boot() {
  content.replaceChildren();
  try {
    await api.plans();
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
  const plans = await api.plans();
  content.innerHTML = `
    <form class="panel" id="plan-form">
      <h2>New plan</h2>
      <label class="field">Name<input name="name" required value="Dip SIP" /></label>
      <label class="field">Monthly budget (Rs)<input name="budget" type="number" min="1" step="1" required value="40000" /></label>
      <label class="field">Allocations, one per line: SYMBOL weight
        <textarea name="legs" rows="4">SMALLCAP 0.4&#10;MIDCAP 0.3&#10;NEXT50 0.3</textarea>
      </label>
      <button class="primary" type="submit">Create draft</button>
      <button type="button" id="from-basket">Create from screener basket</button>
      <p id="plan-note"></p>
    </form>
    <div id="plans"></div>`;
  content.querySelector("#plan-form").addEventListener("submit", createFromForm);
  content.querySelector("#from-basket").addEventListener("click", createFromBasket);
  const list = content.querySelector("#plans");
  if (!plans.length) {
    list.innerHTML = `<p class="empty">No plans yet. Add ETFs from the screener, or type symbols above.</p>`;
    return;
  }
  list.innerHTML = plans.map(planCard).join("");
  list.querySelectorAll("[data-activate]").forEach((button) => {
    button.addEventListener("click", () => run(button, () => api.activatePlan(button.dataset.activate)));
  });
  list.querySelectorAll("[data-preview]").forEach((button) => {
    button.addEventListener("click", () => preview(button));
  });
}

function planCard(plan) {
  const legs = plan.allocations.map((leg) => `${leg.symbol} ${leg.target_weight}`).join(", ");
  return `<article class="panel">
    <h2>${escapeHtml(plan.name)} · ${plan.status}</h2>
    <p>${money(plan.monthly_budget_inr)} / month</p>
    <p>${escapeHtml(legs)}</p>
    <button type="button" data-activate="${plan.id}">Activate</button>
    <button type="button" data-preview="${plan.id}">Preview today</button>
    <p id="preview-${plan.id}"></p>
  </article>`;
}

async function createFromForm(event) {
  event.preventDefault();
  const form = new FormData(event.target);
  const allocations = String(form.get("legs") || "")
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [symbol, weight] = line.split(/\s+/);
      return { symbol, target_weight: Number(weight) };
    });
  await submit({ name: form.get("name"), monthly_budget_inr: Number(form.get("budget")), allocations });
}

async function createFromBasket() {
  const form = new FormData(content.querySelector("#plan-form"));
  await submit({
    name: form.get("name"),
    monthly_budget_inr: Number(form.get("budget")),
    allocations: [],
  });
}

async function submit(body) {
  const note = content.querySelector("#plan-note");
  note.textContent = "";
  try {
    await api.createPlan(body);
    await render();
  } catch (err) {
    note.textContent = err.detail || err.message;
  }
}

async function run(button, action) {
  button.disabled = true;
  try {
    await action();
    await render();
  } catch (err) {
    button.disabled = false;
    button.insertAdjacentText("afterend", " " + (err.detail || err.message));
  }
}

async function preview(button) {
  const note = content.querySelector("#preview-" + button.dataset.preview);
  note.textContent = "Checking…";
  try {
    const decision = await api.previewPlan(button.dataset.preview);
    const reasons = (decision.reasons || []).map((reason) => reason.code).join(", ");
    note.textContent = decision.verdict + (reasons ? " (" + reasons + ")" : "");
  } catch (err) {
    note.textContent = err.detail || err.message;
  }
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[char]);
}
