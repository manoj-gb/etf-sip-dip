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
  screens: () => call("/screens"),
  saveScreen: (body) => call("/screens", { method: "POST", body: JSON.stringify(body) }),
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
