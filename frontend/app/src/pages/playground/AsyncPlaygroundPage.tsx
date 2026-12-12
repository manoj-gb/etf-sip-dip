import { useQuery } from "@tanstack/react-query";
import { Loader2, RefreshCw } from "lucide-react";
import { useState } from "react";
import { apiFetch } from "../../api/client";
import { useAction } from "../../api/useAction";
import { useShell } from "../../app/shell/AppShell";
import { ActionButton } from "../../design-system/primitives/ActionButton";
import { StaleBanner } from "../../design-system/primitives/StaleBanner";
import { useToast } from "../../design-system/primitives/ToastProvider";
import { formatInr, formatIstTime } from "../../lib/format";

export interface DemoOrderRow {
  id: string;
  symbol: string;
  amount_inr: string;
  status: string;
  created_at: string;
}

interface DemoOrderResponse {
  order: DemoOrderRow;
}

export const DEMO_ORDERS_QUERY_KEY = ["orders", "demo"] as const;

export function AsyncPlaygroundPage() {
  const { status: shellStatus } = useShell();
  const toast = useToast();
  const [attemptsSent, setAttemptsSent] = useState(0);

  const ordersQuery = useQuery({
    queryKey: DEMO_ORDERS_QUERY_KEY,
    queryFn: ({ signal }) => apiFetch<DemoOrderRow[]>("/orders/demo", { signal, timeoutMs: 8000 }),
    staleTime: 5_000,
  });

  const placeOrder = useAction<{ symbol: string; amountInr: string }, DemoOrderResponse>({
    actionKey: "place-paper-order-demo",
    slowThresholdMs: 1200,
    invalidateKeys: [DEMO_ORDERS_QUERY_KEY],
    fn: (input, { idempotencyKey }) => {
      setAttemptsSent((n) => n + 1);
      return apiFetch<DemoOrderResponse>("/orders/demo", {
        method: "POST",
        body: { symbol: input.symbol, amount_inr: input.amountInr },
        idempotencyKey,
        timeoutMs: 10_000,
      });
    },
    onSuccess: (res) => {
      toast.push({
        tone: "success",
        title: "Paper order placed",
        description: `${res.order.symbol} · ${formatInr(res.order.amount_inr)} (${res.order.id})`,
      });
    },
    onError: (err) => {
      toast.push({
        tone: "error",
        title: "Order failed",
        description: err.correlationId ? `${err.message} (Ref: ${err.correlationId})` : err.message,
      });
    },
  });

  const orders = ordersQuery.data ?? [];
  const hasOrdersData = ordersQuery.data !== undefined;
  const isUpdating = ordersQuery.isFetching && hasOrdersData;
  const isStaleList = ordersQuery.isError && hasOrdersData;
  const lastUpdatedAt = ordersQuery.dataUpdatedAt > 0 ? new Date(ordersQuery.dataUpdatedAt) : null;

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h1 className="font-display text-page font-bold tracking-tight text-text-heading">
            Async Action &amp; Order Safety Demo
          </h1>
          <p className="mt-1 text-body text-text-muted">
            Verifies single-flight locking, Idempotency-Key reuse on retry, pending feedback, and
            freshness indicators.
          </p>
        </div>
        <span className="tabular-nums-mono rounded-control border border-border bg-panel px-2.5 py-1 text-label text-text-muted">
          Requests dispatched: <strong className="text-text-heading">{attemptsSent}</strong>
        </span>
      </header>

      <section
        aria-labelledby="order-action-heading"
        className="rounded-panel border border-border bg-panel p-4"
      >
        <h2 id="order-action-heading" className="text-section font-semibold text-text-heading">
          Place Paper Order (Single-Flight Contract)
        </h2>
        <p className="mt-1 text-table text-text-muted">
          Click rapidly twice or press Enter twice while pending: only one network request is sent
          with a stable Idempotency-Key.
        </p>

        <div className="mt-4 flex flex-wrap items-start gap-4">
          <ActionButton
            label="Place paper order (NIFTYBEES · Rs 1,500)"
            pendingLabel="Placing order..."
            isPending={placeOrder.isPending}
            isSlow={placeOrder.isSlow}
            disabled={!shellStatus.killSwitchKnown || shellStatus.killSwitch}
            disabledReason={
              !shellStatus.killSwitchKnown
                ? "Order actions are disabled until shell status is loaded."
                : shellStatus.killSwitch
                  ? "Order actions are disabled while the kill switch is ON."
                  : undefined
            }
            error={placeOrder.error}
            onAction={() => void placeOrder.execute({ symbol: "NIFTYBEES", amountInr: "1500" })}
            onRetry={() => void placeOrder.retry()}
          />
        </div>

        <dl className="mt-4 grid grid-cols-1 gap-2 border-t border-border pt-3 text-label sm:grid-cols-3">
          <div>
            <dt className="text-text-muted">Action status</dt>
            <dd
              data-testid="action-status"
              className="mt-0.5 font-medium capitalize text-text-heading"
            >
              {placeOrder.status}
            </dd>
          </div>
          <div>
            <dt className="text-text-muted">Last Idempotency-Key</dt>
            <dd
              data-testid="last-idempotency-key"
              className="tabular-nums-mono mt-0.5 truncate text-text-primary"
            >
              {placeOrder.lastIdempotencyKey ?? "none"}
            </dd>
          </div>
          <div>
            <dt className="text-text-muted">Kill switch guard</dt>
            <dd className="mt-0.5 font-medium text-text-heading">
              {!shellStatus.killSwitchKnown
                ? "Blocked (status unknown)"
                : shellStatus.killSwitch
                  ? "Blocked (ON)"
                  : "Ready (OFF)"}
            </dd>
          </div>
        </dl>
      </section>

      <section
        aria-labelledby="orders-list-heading"
        className="overflow-hidden rounded-panel border border-border bg-panel"
      >
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-4 py-3">
          <div className="flex items-center gap-2">
            <h2 id="orders-list-heading" className="text-section font-semibold text-text-heading">
              Recent Paper Orders
            </h2>
            {isUpdating && (
              <span
                role="status"
                className="inline-flex items-center gap-1.5 rounded-control border border-info/50 bg-raised px-2 py-0.5 text-label font-medium text-info"
              >
                <Loader2 className="h-3 w-3 animate-spin" aria-hidden="true" />
                Updating...
              </span>
            )}
          </div>
          <button
            type="button"
            onClick={() => void ordersQuery.refetch()}
            className="inline-flex items-center gap-1.5 rounded-control border border-border bg-raised px-2.5 py-1 text-label font-medium text-text-primary hover:border-border-strong hover:text-text-heading"
          >
            <RefreshCw className="h-3 w-3" aria-hidden="true" />
            Refresh
          </button>
        </div>

        {isStaleList && (
          <StaleBanner
            lastUpdatedAt={lastUpdatedAt}
            message="Orders list could not refresh — showing last known rows."
            onRetry={() => void ordersQuery.refetch()}
            isRetrying={ordersQuery.isFetching}
          />
        )}

        {ordersQuery.isLoading ? (
          <div role="status" aria-busy="true" aria-label="Loading orders" className="space-y-2 p-4">
            <div className="h-8 animate-pulse rounded-control bg-raised" />
            <div className="h-8 animate-pulse rounded-control bg-raised" />
          </div>
        ) : ordersQuery.isError && !hasOrdersData ? (
          <div role="alert" className="p-6 text-center">
            <p className="text-body font-medium text-down">Could not load orders.</p>
            <p className="mt-1 text-label text-text-muted">{ordersQuery.error.message}</p>
            <button
              type="button"
              onClick={() => void ordersQuery.refetch()}
              className="mt-3 rounded-control border border-border bg-raised px-3 py-1 text-label font-medium text-text-heading hover:bg-panel"
            >
              Retry
            </button>
          </div>
        ) : orders.length === 0 ? (
          <div role="status" className="p-6 text-center text-table text-text-muted">
            No paper orders yet. Place a demo order above to verify single-flight and live refresh.
          </div>
        ) : (
          <div
            tabIndex={0}
            className={`overflow-x-auto transition-opacity ${isUpdating ? "opacity-60" : "opacity-100"}`}
          >
            <table className="w-full border-collapse text-left text-table">
              <thead>
                <tr className="border-b border-border bg-raised text-label uppercase tracking-wide text-text-muted">
                  <th className="sticky left-0 bg-raised px-3 py-2 font-medium whitespace-nowrap">
                    Order ID
                  </th>
                  <th className="px-3 py-2 font-medium whitespace-nowrap">Symbol</th>
                  <th className="px-3 py-2 text-right font-medium whitespace-nowrap">Amount</th>
                  <th className="px-3 py-2 font-medium whitespace-nowrap">Status</th>
                  <th className="px-3 py-2 text-right font-medium whitespace-nowrap">Time (IST)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {orders.map((order) => (
                  <tr key={order.id} className="group table-row-density hover:bg-raised">
                    <td className="tabular-nums-mono sticky left-0 bg-panel px-3 font-medium whitespace-nowrap text-text-heading group-hover:bg-raised">
                      {order.id}
                    </td>
                    <td className="px-3 whitespace-nowrap text-text-primary">{order.symbol}</td>
                    <td className="tabular-nums-mono px-3 text-right whitespace-nowrap">
                      {formatInr(order.amount_inr)}
                    </td>
                    <td className="px-3 whitespace-nowrap text-up">{order.status}</td>
                    <td className="tabular-nums-mono px-3 text-right whitespace-nowrap text-text-muted">
                      {formatIstTime(order.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
