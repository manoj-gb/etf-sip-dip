import { formatInr } from "../../lib/format";
import { ChartContainer } from "./ChartContainer";

export type CalendarDayStatus = "buy" | "skip" | "forced" | "holiday";

export interface HeatmapDay {
  date: string;
  status: CalendarDayStatus;
  amountInr?: string;
  note?: string;
}

const STATUS_STYLE: Record<CalendarDayStatus, { code: string; label: string; tileClass: string }> =
  {
    buy: { code: "B", label: "Buy", tileClass: "border-up/60 bg-raised text-up" },
    skip: { code: "S", label: "Skip", tileClass: "border-border bg-raised text-text-muted" },
    forced: { code: "F", label: "Forced", tileClass: "border-warn/60 bg-raised text-warn" },
    holiday: { code: "H", label: "Holiday", tileClass: "border-border/50 bg-app text-text-muted" },
  };

export function HeatmapCalendar({ title, days }: { title: string; days: readonly HeatmapDay[] }) {
  const tableRows = days.map((d) => [
    d.date,
    STATUS_STYLE[d.status].label,
    d.amountInr ? formatInr(d.amountInr) : "—",
    d.note ?? "",
  ]);

  return (
    <ChartContainer
      title={title}
      isEmpty={days.length === 0}
      tableHeaders={["Date", "Status", "Amount", "Note"]}
      tableRows={tableRows}
    >
      <div className="space-y-3">
        <div className="flex flex-wrap gap-3 text-label text-text-muted">
          {(Object.keys(STATUS_STYLE) as CalendarDayStatus[]).map((key) => (
            <span key={key} className="inline-flex items-center gap-1.5">
              <span
                className={`inline-flex h-5 w-5 items-center justify-center rounded-control border font-mono text-[10px] font-semibold ${STATUS_STYLE[key].tileClass}`}
              >
                {STATUS_STYLE[key].code}
              </span>
              {STATUS_STYLE[key].label}
            </span>
          ))}
        </div>

        <div className="grid grid-cols-5 gap-2 sm:grid-cols-7">
          {days.map((day) => {
            const meta = STATUS_STYLE[day.status];
            const dayNum = day.date.slice(-2);
            return (
              <div
                key={day.date}
                title={`${day.date} · ${meta.label}${day.amountInr ? ` · ${formatInr(day.amountInr)}` : ""}${day.note ? ` · ${day.note}` : ""}`}
                className={`flex flex-col items-center justify-center rounded-control border p-2 ${meta.tileClass}`}
              >
                <span className="tabular-nums-mono text-[10px] text-text-muted">{dayNum}</span>
                <span className="mt-0.5 font-mono text-table font-bold">{meta.code}</span>
              </div>
            );
          })}
        </div>
      </div>
    </ChartContainer>
  );
}
