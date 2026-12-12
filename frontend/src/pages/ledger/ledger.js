import { ApiError, api } from "../../api.js";
import { money } from "../../format.js";
import { loginForm, mountShell, showError } from "../../shell.js";

const content = mountShell("ledger");
boot();

async function boot() {
  content.replaceChildren();
  try {
    await api.cash();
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
  const [cash, holdings, orders] = await Promise.all([api.cash(), api.holdings(), api.orders()]);
  content.innerHTML = `
    <div class="metrics">
      <div class="stat"><div class="k">Carry</div><div class="v">${money(cash.carry_inr)}</div></div>
      <div class="stat"><div class="k">Invariant</div><div class="v">${cash.balanced ? "Holds" : "Broken"}</div></div>
    </div>
    <p class="toolbar">
      <a href="/api/v1/ledger/export.csv?table=orders">Orders CSV</a>
      <a href="/api/v1/ledger/export.csv?table=fills">Fills CSV</a>
      <a href="/api/v1/ledger/export.csv?table=cash">Cash CSV</a>
    </p>
    <section class="panel"><h2>Holdings</h2>${table(holdings, ["symbol", "qty", "avg_cost", "invested_inr", "market_value_inr", "unrealised_inr"])}</section>
    <section class="panel"><h2>Orders</h2>${table(orders, ["symbol", "qty", "status", "spend_inr"])}</section>
    <section class="panel"><h2>Cash</h2>${table(cash.entries, ["ts", "type", "symbol", "amount_inr", "balance_after_inr"])}</section>`;
}

function table(rows, columns) {
  if (!rows.length) return `<p class="empty">Nothing here yet.</p>`;
  const head = columns.map((column) => `<th class="left">${column}</th>`).join("");
  const body = rows
    .map((row) => `<tr>${columns.map((column) => `<td class="left">${row[column] ?? ""}</td>`).join("")}</tr>`)
    .join("");
  return `<div class="table-wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}
