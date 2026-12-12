import { useQueryClient, type QueryKey } from "@tanstack/react-query";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, generateIdempotencyKey } from "./client";

/**
 * Module-level single-flight registry keyed by actionKey.
 * Guarantees that even synchronous rapid double clicks or sibling triggers
 * can NEVER dispatch a second concurrent request for the same logical action.
 */
const inFlightKeys = new Set<string>();

function updateBeforeUnloadGuard() {
  if (typeof window === "undefined") return;
  if (inFlightKeys.size > 0) {
    window.addEventListener("beforeunload", handleBeforeUnload);
  } else {
    window.removeEventListener("beforeunload", handleBeforeUnload);
  }
}

function handleBeforeUnload(event: BeforeUnloadEvent) {
  if (inFlightKeys.size > 0) {
    event.preventDefault();
  }
}

export function clearInFlightActionsForTests(): void {
  inFlightKeys.clear();
  updateBeforeUnloadGuard();
}

export type ActionStatus = "idle" | "pending" | "success" | "error";

export interface ActionContext {
  idempotencyKey: string;
}

export interface UseActionOptions<TInput, TResult> {
  /** Stable key identifying the action (e.g. "place-paper-order", "kill-switch"). */
  actionKey: string;
  /** Async handler; receives a stable Idempotency-Key reused across retries until success. */
  fn: (input: TInput, ctx: ActionContext) => Promise<TResult>;
  /** Related TanStack Query keys invalidated on success so views immediately refetch. */
  invalidateKeys?: readonly QueryKey[];
  /** Milliseconds before showing "Taking longer than usual" feedback. Defaults to 2500ms. */
  slowThresholdMs?: number;
  onSuccess?: (result: TResult, ctx: ActionContext) => void;
  onError?: (error: ApiError, ctx: ActionContext) => void;
}

export interface UseActionReturn<TInput, TResult> {
  execute: (input: TInput) => Promise<TResult | undefined>;
  retry: () => Promise<TResult | undefined>;
  reset: () => void;
  status: ActionStatus;
  isPending: boolean;
  isSlow: boolean;
  data: TResult | undefined;
  error: ApiError | null;
  lastIdempotencyKey: string | null;
}

export function useAction<TInput = void, TResult = unknown>(
  options: UseActionOptions<TInput, TResult>,
): UseActionReturn<TInput, TResult> {
  const { actionKey, fn, invalidateKeys, slowThresholdMs = 2500, onSuccess, onError } = options;

  const queryClient = useQueryClient();
  const [status, setStatus] = useState<ActionStatus>("idle");
  const [isSlow, setIsSlow] = useState(false);
  const [data, setData] = useState<TResult | undefined>(undefined);
  const [error, setError] = useState<ApiError | null>(null);
  const [lastIdempotencyKey, setLastIdempotencyKey] = useState<string | null>(null);

  const isMountedRef = useRef(true);
  const localLockRef = useRef(false);
  const pendingKeyRef = useRef<string | null>(null);
  const lastInputRef = useRef<TInput | undefined>(undefined);
  const fnRef = useRef(fn);
  const onSuccessRef = useRef(onSuccess);
  const onErrorRef = useRef(onError);
  const invalidateKeysRef = useRef(invalidateKeys);

  useEffect(() => {
    fnRef.current = fn;
    onSuccessRef.current = onSuccess;
    onErrorRef.current = onError;
    invalidateKeysRef.current = invalidateKeys;
  }, [fn, onSuccess, onError, invalidateKeys]);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      // Unmounting NEVER aborts an in-flight mutation; it only suppresses stale setState calls.
      isMountedRef.current = false;
    };
  }, []);

  const run = useCallback(
    async (input: TInput): Promise<TResult | undefined> => {
      if (localLockRef.current || inFlightKeys.has(actionKey)) {
        return undefined;
      }

      localLockRef.current = true;
      inFlightKeys.add(actionKey);
      updateBeforeUnloadGuard();

      const samePayload =
        lastInputRef.current === undefined ||
        JSON.stringify(lastInputRef.current) === JSON.stringify(input);
      const idempotencyKey =
        pendingKeyRef.current && samePayload ? pendingKeyRef.current : generateIdempotencyKey();
      pendingKeyRef.current = idempotencyKey;
      lastInputRef.current = input;

      if (isMountedRef.current) {
        setStatus("pending");
        setError(null);
        setIsSlow(false);
        setLastIdempotencyKey(idempotencyKey);
      }

      const slowTimer =
        slowThresholdMs > 0
          ? setTimeout(() => {
              if (isMountedRef.current && localLockRef.current) {
                setIsSlow(true);
              }
            }, slowThresholdMs)
          : null;

      try {
        const result = await fnRef.current(input, { idempotencyKey });

        // Rotate key after success so the next logical user intent gets a fresh key
        pendingKeyRef.current = null;

        if (invalidateKeysRef.current) {
          await Promise.all(
            invalidateKeysRef.current.map((queryKey) =>
              queryClient.invalidateQueries({ queryKey }),
            ),
          );
        }

        if (isMountedRef.current) {
          setData(result);
          setStatus("success");
          setIsSlow(false);
        }
        onSuccessRef.current?.(result, { idempotencyKey });
        return result;
      } catch (err) {
        const normalized =
          err instanceof ApiError
            ? err
            : new ApiError(0, err instanceof Error ? err.message : "Action failed");

        if (isMountedRef.current) {
          setError(normalized);
          setStatus("error");
          setIsSlow(false);
        }
        onErrorRef.current?.(normalized, { idempotencyKey });
        return undefined;
      } finally {
        if (slowTimer !== null) clearTimeout(slowTimer);
        localLockRef.current = false;
        inFlightKeys.delete(actionKey);
        updateBeforeUnloadGuard();
      }
    },
    [actionKey, queryClient, slowThresholdMs],
  );

  const execute = useCallback((input: TInput) => run(input), [run]);
  const retry = useCallback(() => run(lastInputRef.current as TInput), [run]);
  const reset = useCallback(() => {
    if (localLockRef.current) return;
    pendingKeyRef.current = null;
    setStatus("idle");
    setError(null);
    setIsSlow(false);
    setData(undefined);
  }, []);

  return {
    execute,
    retry,
    reset,
    status,
    isPending: status === "pending",
    isSlow,
    data,
    error,
    lastIdempotencyKey,
  };
}
