export interface ConfusionMatrixProps {
  title: string;
  tp: number;
  fp: number;
  fn: number;
  tn: number;
}

function pct(num: number, den: number): string {
  if (den <= 0) return "0.0%";
  return `${((num / den) * 100).toFixed(1)}%`;
}

export function ConfusionMatrix({ title, tp, fp, fn, tn }: ConfusionMatrixProps) {
  const total = tp + fp + fn + tn;
  const precision = pct(tp, tp + fp);
  const recall = pct(tp, tp + fn);
  const accuracy = pct(tp + tn, total);

  return (
    <section
      aria-label={title}
      className="overflow-hidden rounded-panel border border-border bg-panel p-4"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h3 className="text-section font-semibold text-text-heading">{title}</h3>
        <span className="tabular-nums-mono text-label text-text-muted">n = {total}</span>
      </div>

      <div tabIndex={0} className="mt-3 overflow-x-auto">
        <table aria-label={title} className="w-full border-collapse text-center text-table">
          <thead>
            <tr className="text-label uppercase tracking-wide text-text-muted">
              <th className="p-2 text-left font-medium">Actual \ Pred</th>
              <th className="p-2 font-medium">Pred Buy</th>
              <th className="p-2 font-medium">Pred Skip</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <th scope="row" className="p-2 text-left text-label font-medium text-text-muted">
                Actual Dip
              </th>
              <td className="rounded-control border border-up/60 bg-raised p-3">
                <div className="tabular-nums-mono text-section font-bold text-up">{tp}</div>
                <div className="text-label text-text-muted">TP ({pct(tp, total)})</div>
              </td>
              <td className="rounded-control border border-warn/50 bg-raised p-3">
                <div className="tabular-nums-mono text-section font-bold text-warn">{fn}</div>
                <div className="text-label text-text-muted">FN ({pct(fn, total)})</div>
              </td>
            </tr>
            <tr>
              <th scope="row" className="p-2 text-left text-label font-medium text-text-muted">
                Actual Up
              </th>
              <td className="rounded-control border border-down/60 bg-raised p-3">
                <div className="tabular-nums-mono text-section font-bold text-down">{fp}</div>
                <div className="text-label text-text-muted">FP ({pct(fp, total)})</div>
              </td>
              <td className="rounded-control border border-border bg-raised p-3">
                <div className="tabular-nums-mono text-section font-bold text-text-heading">
                  {tn}
                </div>
                <div className="text-label text-text-muted">TN ({pct(tn, total)})</div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <dl className="mt-3 grid grid-cols-3 gap-2 border-t border-border pt-3 text-center text-label">
        <div>
          <dt className="text-text-muted">Accuracy</dt>
          <dd className="tabular-nums-mono mt-0.5 font-semibold text-text-heading">{accuracy}</dd>
        </div>
        <div>
          <dt className="text-text-muted">Precision</dt>
          <dd className="tabular-nums-mono mt-0.5 font-semibold text-text-heading">{precision}</dd>
        </div>
        <div>
          <dt className="text-text-muted">Recall</dt>
          <dd className="tabular-nums-mono mt-0.5 font-semibold text-text-heading">{recall}</dd>
        </div>
      </dl>
    </section>
  );
}
