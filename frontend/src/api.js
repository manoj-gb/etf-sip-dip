const root = "/api/v1";

export class ApiError extends Error {
  constructor(status, detail, correlationId) {
    super(typeof detail === "string" ? detail : "request failed");
    this.status = status;
    this.detail = detail;
    this.correlationId = correlationId;
  }
}

async function call(path, options = {}) {
  const response = await fetch(root + path, {
    credentials: "same-origin",
    headers: { "content-type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (response.status === 204) return null;
  const correlationId = response.headers.get("x-correlation-id");
  const type = response.headers.get("content-type") || "";
  const body = type.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    throw new ApiError(response.status, body.detail || body, correlationId);
  }
  return body;
}

export const api = {
  login: (password) => call("/auth/login", { method: "POST", body: JSON.stringify({ password }) }),
  config: () => call("/config"),
  metrics: () => call("/etfs/metrics"),
  screen: (body) => call("/etfs", { method: "POST", body: JSON.stringify(body) }),
  detail: (symbol) => call("/etfs/" + encodeURIComponent(symbol)),
  bars: (symbol, interval) => call("/etfs/" + encodeURIComponent(symbol) + "/bars?interval=" + interval),
  tracking: (symbol) => call("/etfs/" + encodeURIComponent(symbol) + "/tracking"),
  compare: (symbols) => call("/etfs/compare?symbols=" + encodeURIComponent(symbols.join(","))),
  basket: (symbol) => call("/etfs/" + encodeURIComponent(symbol) + "/basket", { method: "POST" }),
  plans: () => call("/plans"),
  createPlan: (body) => call("/plans", { method: "POST", body: JSON.stringify(body) }),
  activatePlan: (id) => call("/plans/" + id + "/activate", { method: "POST" }),
  previewPlan: (id) => call("/plans/" + id + "/preview", { method: "POST" }),
  decisions: () => call("/decisions"),
  replay: (id) => call("/decisions/" + id + "/replay", { method: "POST" }),
  holdings: () => call("/holdings"),
  cash: () => call("/ledger/cash"),
  orders: () => call("/orders"),
  leaderboard: (scope = "walk_forward") => call("/ml/leaderboard?scope=" + encodeURIComponent(scope)),
  startRun: (body) => call("/ml/runs", { method: "POST", body: JSON.stringify(body) }),
  modelMetrics: (key, scope) =>
    call("/ml/models/" + encodeURIComponent(key) + "/metrics?scope=" + encodeURIComponent(scope)),
  metricHistory: (key, metric, scope) =>
    call(
      "/ml/models/" +
        encodeURIComponent(key) +
        "/metrics/history?metric=" +
        encodeURIComponent(metric) +
        "&scope=" +
        encodeURIComponent(scope),
    ),
  predictions: (model) => call("/ml/predictions?model=" + encodeURIComponent(model)),
  eligibility: (key) => call("/ml/models/" + encodeURIComponent(key) + "/eligibility"),
  explain: (id) => call("/ml/predictions/" + encodeURIComponent(id) + "/explain"),
  drift: () => call("/ml/drift"),
  setMode: (key, mode, reason) =>
    call("/ml/models/" + encodeURIComponent(key) + "/mode", {
      method: "PUT",
      body: JSON.stringify({ mode, reason }),
    }),
  screens: () => call("/screens"),
  saveScreen: (body) => call("/screens", { method: "POST", body: JSON.stringify(body) }),
  project: (body) => call("/projections", { method: "POST", body: JSON.stringify(body) }),
  historyCheck: (symbols) => call("/projections/history-check?symbols=" + encodeURIComponent(symbols)),
  startBacktest: (body) => call("/backtests", { method: "POST", body: JSON.stringify(body) }),
  backtest: (id) => call("/backtests/" + id),
  exportCsv: async (body) => {
    const response = await fetch(root + "/etfs/export.csv", {
      method: "POST",
      credentials: "same-origin",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!response.ok) throw new ApiError(response.status, "export failed", response.headers.get("x-correlation-id"));
    return response.text();
  },
};
