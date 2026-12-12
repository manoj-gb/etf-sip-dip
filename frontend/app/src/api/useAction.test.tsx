import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "./client";
import { clearInFlightActionsForTests, useAction } from "./useAction";

function createWrapper(queryClient: QueryClient) {
  return function Wrapper({ children }: { children: ReactNode }) {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
  };
}

describe("useAction", () => {
  afterEach(() => {
    clearInFlightActionsForTests();
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("enforces single-flight: rapid double execution sends exactly one request", async () => {
    const queryClient = new QueryClient();
    let resolveFn!: (val: { orderId: string }) => void;
    const fn = vi.fn(
      () =>
        new Promise<{ orderId: string }>((resolve) => {
          resolveFn = resolve;
        }),
    );

    const { result } = renderHook(
      () => useAction<{ symbol: string }, { orderId: string }>({ actionKey: "demo-order", fn }),
      { wrapper: createWrapper(queryClient) },
    );

    let p1!: Promise<{ orderId: string } | undefined>;
    let p2!: Promise<{ orderId: string } | undefined>;
    act(() => {
      p1 = result.current.execute({ symbol: "NIFTYBEES" });
      p2 = result.current.execute({ symbol: "NIFTYBEES" });
    });

    expect(fn).toHaveBeenCalledTimes(1);
    expect(result.current.isPending).toBe(true);

    await act(async () => {
      resolveFn({ orderId: "ord-1" });
      await Promise.all([p1, p2]);
    });

    expect(fn).toHaveBeenCalledTimes(1);
    expect(result.current.isPending).toBe(false);
    expect(result.current.status).toBe("success");
  });

  it("reuses the same Idempotency-Key across retry after failure, and rotates after success", async () => {
    const queryClient = new QueryClient();
    const seenKeys: string[] = [];
    let attempt = 0;

    const fn = vi.fn(async (_input: void, ctx: { idempotencyKey: string }) => {
      seenKeys.push(ctx.idempotencyKey);
      attempt += 1;
      if (attempt === 1) {
        throw new ApiError(500, "Upstream broker timeout", "corr-retry-1");
      }
      return { ok: true };
    });

    const { result } = renderHook(() => useAction({ actionKey: "idem-test", fn }), {
      wrapper: createWrapper(queryClient),
    });

    // Attempt 1 fails
    await act(async () => {
      await result.current.execute();
    });
    expect(result.current.status).toBe("error");
    expect(result.current.error?.correlationId).toBe("corr-retry-1");

    // Attempt 2 (primary execute after failure) succeeds with the EXACT SAME idempotency key
    await act(async () => {
      await result.current.execute();
    });
    expect(result.current.status).toBe("success");
    expect(seenKeys[1]).toBe(seenKeys[0]);

    // Attempt 3 (new logical order after success) gets a BRAND NEW key
    await act(async () => {
      await result.current.execute();
    });
    expect(seenKeys[2]).not.toBe(seenKeys[1]);
  });

  it("rotates the Idempotency-Key when a later execute uses a different payload after failure", async () => {
    const queryClient = new QueryClient();
    const seen: { enabled: boolean; key: string }[] = [];

    const fn = vi.fn(async (input: { enabled: boolean }, ctx: { idempotencyKey: string }) => {
      seen.push({ enabled: input.enabled, key: ctx.idempotencyKey });
      if (input.enabled) {
        throw new ApiError(500, "kill switch timeout", "corr-ks-timeout");
      }
      return { enabled: false };
    });

    const { result } = renderHook(
      () => useAction<{ enabled: boolean }, { enabled: boolean }>({ actionKey: "ks-rotate", fn }),
      { wrapper: createWrapper(queryClient) },
    );

    await act(async () => {
      await result.current.execute({ enabled: true });
    });
    expect(result.current.status).toBe("error");

    await act(async () => {
      await result.current.execute({ enabled: false });
    });
    expect(seen).toHaveLength(2);
    expect(seen[1]?.key).not.toBe(seen[0]?.key);
    expect(seen[1]?.enabled).toBe(false);
  });

  it("sets isSlow after slowThresholdMs and invalidates related query keys on success", async () => {
    vi.useFakeTimers();
    const queryClient = new QueryClient();
    const invalidateSpy = vi.spyOn(queryClient, "invalidateQueries");
    let resolveFn!: (v: string) => void;
    const fn = vi.fn(
      () =>
        new Promise<string>((resolve) => {
          resolveFn = resolve;
        }),
    );

    const { result } = renderHook(
      () =>
        useAction({
          actionKey: "slow-action",
          fn,
          slowThresholdMs: 500,
          invalidateKeys: [["orders"], ["holdings"]],
        }),
      { wrapper: createWrapper(queryClient) },
    );

    let pendingPromise!: Promise<string | undefined>;
    act(() => {
      pendingPromise = result.current.execute();
    });

    expect(result.current.isSlow).toBe(false);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(550);
    });
    expect(result.current.isSlow).toBe(true);

    await act(async () => {
      resolveFn("done");
      await pendingPromise;
    });

    expect(result.current.isSlow).toBe(false);
    expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ["orders"] });
    expect(invalidateSpy).toHaveBeenCalledWith({ queryKey: ["holdings"] });
  });

  it("does not abort an in-flight mutation when the calling component unmounts", async () => {
    const queryClient = new QueryClient();
    let completed = false;
    let resolveFn!: () => void;

    const fn = vi.fn(
      () =>
        new Promise<void>((resolve) => {
          resolveFn = () => {
            completed = true;
            resolve();
          };
        }),
    );

    const { result, unmount } = renderHook(() => useAction({ actionKey: "unmount-safe", fn }), {
      wrapper: createWrapper(queryClient),
    });

    act(() => {
      void result.current.execute();
    });
    unmount();

    resolveFn();
    await Promise.resolve();
    expect(completed).toBe(true);
  });
});
