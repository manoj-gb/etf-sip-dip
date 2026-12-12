import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  DEFAULT_MARKET_SCHEDULE,
  getMarketStatus,
  type MarketScheduleConfig,
  type MarketStatus,
} from "../lib/format";
import { ApiError, apiFetch } from "./client";
import type { paths as ShellPaths } from "./generated/shell";
import { useAction } from "./useAction";

type RawShellStatus =
  ShellPaths["/api/v1/shell/status"]["get"]["responses"]["200"]["content"]["application/json"];

interface FallbackConfigShape {
  risk?: { mode?: "paper" | "live"; kill_switch?: boolean };
  market?: { timezone?: string; open?: string; close?: string };
  schedule?: { decision_window_start?: string; order_cutoff?: string };
}

export interface ShellStatus {
  mode: "paper" | "live";
  killSwitch: boolean;
  killSwitchKnown: boolean;
  marketStatus: MarketStatus;
  nowIst: string;
  staleData: boolean;
  quotesUpdatedAt: string | null;
  schedule: MarketScheduleConfig;
  source: "shell-endpoint" | "config-fallback" | "offline-default";
}

export const SHELL_STATUS_QUERY_KEY = ["shell", "status"] as const;

type ResolvedShellStatus = Omit<ShellStatus, "killSwitchKnown">;

async function fetchShellStatus(signal?: AbortSignal): Promise<ResolvedShellStatus> {
  try {
    const raw = await apiFetch<RawShellStatus>("/shell/status", { signal, timeoutMs: 8000 });
    return {
      mode: raw.mode === "live" ? "live" : "paper",
      killSwitch: Boolean(raw.kill_switch),
      marketStatus: raw.market_status ?? getMarketStatus(new Date()),
      nowIst: raw.now_ist ?? new Date().toISOString(),
      staleData: Boolean(raw.stale_data),
      quotesUpdatedAt: typeof raw.quotes_updated_at === "string" ? raw.quotes_updated_at : null,
      schedule: DEFAULT_MARKET_SCHEDULE,
      source: "shell-endpoint",
    };
  } catch (err) {
    // Expected until spec 001 exposes /api/v1/shell/status: fall back to GET /api/v1/config
    if (err instanceof ApiError && err.status === 404) {
      const cfg = await apiFetch<FallbackConfigShape>("/config", { signal, timeoutMs: 8000 });
      const schedule: MarketScheduleConfig = {
        timezone: cfg.market?.timezone ?? DEFAULT_MARKET_SCHEDULE.timezone,
        open: cfg.market?.open ?? DEFAULT_MARKET_SCHEDULE.open,
        decisionWindowStart:
          cfg.schedule?.decision_window_start ?? DEFAULT_MARKET_SCHEDULE.decisionWindowStart,
        orderCutoff: cfg.schedule?.order_cutoff ?? DEFAULT_MARKET_SCHEDULE.orderCutoff,
        close: cfg.market?.close ?? DEFAULT_MARKET_SCHEDULE.close,
      };
      return {
        mode: cfg.risk?.mode === "live" ? "live" : "paper",
        killSwitch: Boolean(cfg.risk?.kill_switch),
        marketStatus: getMarketStatus(new Date(), schedule),
        nowIst: new Date().toISOString(),
        staleData: true,
        quotesUpdatedAt: null,
        schedule,
        source: "config-fallback",
      };
    }
    throw err;
  }
}

export function useShellStatus() {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: SHELL_STATUS_QUERY_KEY,
    queryFn: ({ signal }) => fetchShellStatus(signal),
    refetchInterval: 30_000,
    staleTime: 10_000,
  });

  const killSwitchAction = useAction<{ enabled: boolean }, { enabled: boolean }>({
    actionKey: "risk-kill-switch",
    invalidateKeys: [SHELL_STATUS_QUERY_KEY],
    fn: ({ enabled }, { idempotencyKey }) =>
      apiFetch<{ enabled: boolean }>("/risk/kill-switch", {
        method: "PUT",
        body: { enabled },
        idempotencyKey,
      }),
    onSuccess: (result) => {
      queryClient.setQueryData<ResolvedShellStatus>(SHELL_STATUS_QUERY_KEY, (prev) =>
        prev === undefined ? prev : { ...prev, killSwitch: result.enabled },
      );
    },
  });

  const refetchAfterAmbiguousFailure = async <T>(result: T | undefined): Promise<T | undefined> => {
    if (result === undefined) {
      await query.refetch();
    }
    return result;
  };

  const toggleKillSwitch = {
    ...killSwitchAction,
    execute: async (input: { enabled: boolean }) =>
      refetchAfterAmbiguousFailure(await killSwitchAction.execute(input)),
    retry: async () => refetchAfterAmbiguousFailure(await killSwitchAction.retry()),
  };

  const authRequired = query.error instanceof ApiError && query.error.status === 401;

  const status: ShellStatus = {
    ...(query.data ?? {
      mode: "paper", // pragma: allowlist secret
      killSwitch: !query.isSuccess,
      marketStatus: getMarketStatus(new Date()),
      nowIst: new Date().toISOString(),
      staleData: query.isError && !authRequired,
      quotesUpdatedAt: null,
      schedule: DEFAULT_MARKET_SCHEDULE,
      source: "offline-default",
    }),
    killSwitchKnown: query.data !== undefined,
  };

  return {
    status,
    authRequired,
    isLoading: query.isLoading,
    isFetching: query.isFetching,
    isError: query.isError,
    isStale: !authRequired && (status.staleData || query.isError),
    lastUpdatedAt: status.quotesUpdatedAt
      ? new Date(status.quotesUpdatedAt)
      : query.isError && query.dataUpdatedAt > 0
        ? new Date(query.dataUpdatedAt)
        : null,
    refetch: query.refetch,
    toggleKillSwitch,
  };
}
