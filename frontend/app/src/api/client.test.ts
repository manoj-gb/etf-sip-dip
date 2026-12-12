import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiFetch } from "./client";

describe("apiFetch", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  it("sends credentials, JSON headers, and optional Idempotency-Key", async () => {
    const mockFetch = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ ok: true }), {
        status: 200,
        headers: { "content-type": "application/json", "x-correlation-id": "corr-123" },
      }),
    );
    vi.stubGlobal("fetch", mockFetch);

    const result = await apiFetch<{ ok: boolean }>("/orders/demo", {
      method: "POST",
      body: { symbol: "NIFTYBEES" },
      idempotencyKey: "idem-abc",
    });

    expect(result).toEqual({ ok: true });
    expect(mockFetch).toHaveBeenCalledTimes(1);
    const [url, init] = mockFetch.mock.calls[0] as [string, RequestInit];
    expect(url).toBe("/api/v1/orders/demo");
    expect(init.credentials).toBe("same-origin");
    expect(init.method).toBe("POST");
    const headers = new Headers(init.headers);
    expect(headers.get("content-type")).toBe("application/json");
    expect(headers.get("Idempotency-Key")).toBe("idem-abc");
  });

  it("normalizes HTTP failures into ApiError with status, detail, and x-correlation-id", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Kill switch is enabled" }), {
          status: 409,
          headers: {
            "content-type": "application/json",
            "x-correlation-id": "corr-kill-409",
          },
        }),
      ),
    );

    await expect(apiFetch("/orders/demo", { method: "POST" })).rejects.toMatchObject({
      name: "ApiError",
      status: 409,
      detail: "Kill switch is enabled",
      correlationId: "corr-kill-409",
      isTimeout: false,
      isNetworkError: false,
    });
  });

  it("aborts and throws timeout ApiError when request exceeds timeoutMs", async () => {
    vi.useFakeTimers();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((_url: string, init?: RequestInit) => {
        return new Promise((_resolve, reject) => {
          init?.signal?.addEventListener("abort", () => {
            reject(new DOMException("Aborted", "AbortError"));
          });
        });
      }),
    );

    const promise = apiFetch("/slow", { timeoutMs: 200 });
    const assertion = expect(promise).rejects.toBeInstanceOf(ApiError);
    await vi.advanceTimersByTimeAsync(250);
    await assertion;
    await expect(promise).rejects.toMatchObject({ isTimeout: true, status: 0 });
  });

  it("returns null on 204 No Content", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(null, { status: 204 })));
    const result = await apiFetch<null>("/noop", { method: "POST" });
    expect(result).toBeNull();
  });
});
