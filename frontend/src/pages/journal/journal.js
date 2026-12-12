import { ApiError, api } from "../../api.js";
import { loginForm, mountShell, showError } from "../../shell.js";

const content = mountShell("journal");
boot();

async function boot() {
  content.replaceChildren();
  try {
    await api.decisions();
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
  const rows = await api.decisions();
  if (!rows.length) {
    content.innerHTML = `<p class="empty">No decisions yet. Activate a plan and run the decision window.</p>`;
    return;
  }
  content.innerHTML = `<div class="table-wrap"><table>
    <thead><tr><th class="left">Date</th><th class="left">Verdict</th><th class="left">Reasons</th><th class="left">Replay</th><th></th></tr></thead>
    <tbody>
      ${rows.map((row) => `<tr>
        <td class="left">${row.trading_date}</td>
        <td class="left">${row.verdict}</td>
        <td class="left">${(row.reasons || []).map((reason) => reason.code).join(", ") || "—"}</td>
        <td class="left" id="replay-${row.id}">${row.replay_status}</td>
        <td><button type="button" data-replay="${row.id}">Replay</button></td>
      </tr>`).join("")}
    </tbody></table></div>`;
  content.querySelectorAll("[data-replay]").forEach((button) => {
    button.addEventListener("click", async () => {
      const cell = content.querySelector("#replay-" + button.dataset.replay);
      cell.textContent = "…";
      try {
        const outcome = await api.replay(button.dataset.replay);
        cell.textContent = outcome.status;
      } catch (err) {
        cell.textContent = err.detail || err.message;
      }
    });
  });
}
