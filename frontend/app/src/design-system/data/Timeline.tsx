import { formatIstDateTime } from "../../lib/format";

export interface TimelineEvent {
  id: string;
  timestamp: string | Date;
  title: string;
  detail?: string;
  tone?: "neutral" | "up" | "down" | "warn" | "info";
  correlationId?: string;
}

const DOT_CLASS = {
  neutral: "bg-text-muted",
  up: "bg-up",
  down: "bg-down",
  warn: "bg-warn",
  info: "bg-info",
};

export function Timeline({ events }: { events: readonly TimelineEvent[] }) {
  return (
    <ol className="space-y-3 rounded-panel border border-border bg-panel p-4">
      {events.map((event) => (
        <li key={event.id} className="flex items-start gap-3">
          <span
            aria-hidden="true"
            className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${DOT_CLASS[event.tone ?? "neutral"]}`}
          />
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <p className="text-body font-medium text-text-heading">{event.title}</p>
              <time className="tabular-nums-mono text-label text-text-muted">
                {formatIstDateTime(event.timestamp)}
              </time>
            </div>
            {event.detail && <p className="mt-0.5 text-table text-text-primary">{event.detail}</p>}
            {event.correlationId && (
              <p className="tabular-nums-mono mt-0.5 text-label text-text-muted">
                Ref: {event.correlationId}
              </p>
            )}
          </div>
        </li>
      ))}
    </ol>
  );
}
