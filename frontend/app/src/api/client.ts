const API_ROOT = "/api/v1";
const ENV_TIMEOUT = Number(import.meta.env.VITE_API_TIMEOUT_MS);
export const DEFAULT_API_TIMEOUT_MS =
  Number.isFinite(ENV_TIMEOUT) && ENV_TIMEOUT > 0 ? ENV_TIMEOUT : 15_000;

export class ApiError extends Error {
  readonly status: number;
  readonly detail: unknown;
  readonly correlationId: string | null;
  readonly isTimeout: boolean;
  readonly isNetworkError: boolean;

  constructor(
    status: number,
    detail: unknown,
    correlationId: string | null = null,
    opts: { isTimeout?: boolean; isNetworkError?: boolean } = {},
  ) {
    const message =
      typeof detail === "string"
        ? detail
        : detail && typeof detail === "object" && "message" in detail
          ? String((detail as { message: unknown }).message)
          : status > 0
            ? `Request failed with status ${status}`
            : "Request failed";
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
    this.correlationId = correlationId;
    this.isTimeout = opts.isTimeout ?? false;
    this.isNetworkError = opts.isNetworkError ?? false;
  }
}

export interface ApiFetchOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  headers?: Record<string, string>;
  signal?: AbortSignal;
  timeoutMs?: number;
  idempotencyKey?: string;
}

export function generateIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `idem-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

/**
 * Single HTTP boundary for the React app. No UI component may call fetch() directly.
 */
export async function apiFetch<T>(path: string, options: ApiFetchOptions = {}): Promise<T> {
  const {
    method = "GET",
    body,
    headers = {},
    signal: callerSignal,
    timeoutMs = DEFAULT_API_TIMEOUT_MS,
    idempotencyKey,
  } = options;

  const url = path.startsWith("/api/")
    ? path
    : `${API_ROOT}${path.startsWith("/") ? path : `/${path}`}`;

  const controller = new AbortController();
  let timedOut = false;

  const onCallerAbort = () => controller.abort();
  if (callerSignal) {
    if (callerSignal.aborted) {
      controller.abort();
    } else {
      callerSignal.addEventListener("abort", onCallerAbort, { once: true });
    }
  }

  const timer =
    timeoutMs > 0
      ? setTimeout(() => {
          timedOut = true;
          controller.abort();
        }, timeoutMs)
      : null;

  const requestHeaders: Record<string, string> = {
    Accept: "application/json",
    ...headers,
  };
  if (
    body !== undefined &&
    !("content-type" in requestHeaders) &&
    !("Content-Type" in requestHeaders)
  ) {
    requestHeaders["content-type"] = "application/json";
  }
  if (idempotencyKey) {
    requestHeaders["Idempotency-Key"] = idempotencyKey;
  }

  try {
    const response = await fetch(url, {
      method,
      credentials: "same-origin",
      headers: requestHeaders,
      body: body === undefined ? undefined : typeof body === "string" ? body : JSON.stringify(body),
      signal: controller.signal,
    });

    if (response.status === 204) {
      return null as T;
    }

    const correlationId = response.headers.get("x-correlation-id");
    const contentType = response.headers.get("content-type") ?? "";
    const parsed = contentType.includes("application/json")
      ? await response.json().catch(() => null)
      : await response.text().catch(() => "");

    if (!response.ok) {
      const detail =
        parsed && typeof parsed === "object" && "detail" in parsed
          ? (parsed as { detail: unknown }).detail
          : parsed || response.statusText;
      throw new ApiError(response.status, detail, correlationId);
    }

    return parsed as T;
  } catch (err) {
    if (err instanceof ApiError) {
      throw err;
    }
    if (timedOut) {
      throw new ApiError(0, "Request timed out. Please retry.", null, { isTimeout: true });
    }
    if (err instanceof DOMException && err.name === "AbortError") {
      throw err;
    }
    throw new ApiError(
      0,
      err instanceof Error ? err.message : "Network error. Check your connection.",
      null,
      { isNetworkError: true },
    );
  } finally {
    if (timer !== null) clearTimeout(timer);
    if (callerSignal) callerSignal.removeEventListener("abort", onCallerAbort);
  }
}

export function isRetryableQueryError(error: unknown): boolean {
  if (error instanceof ApiError) {
    if (error.isNetworkError || error.isTimeout) return true;
    return error.status >= 500;
  }
  return false;
}
