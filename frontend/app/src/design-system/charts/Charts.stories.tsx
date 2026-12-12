import type { Meta, StoryObj } from "@storybook/react-vite";
import {
  SAMPLE_CALIBRATION_BINS,
  SAMPLE_CANDLES,
  SAMPLE_EQUITY_CURVE,
  SAMPLE_HEATMAP_DAYS,
  SAMPLE_MARKERS,
  SAMPLE_SMAS,
} from "../../pages/gallery/fixtures";
import {
  CalibrationCurve,
  ConfusionMatrix,
  EquityCurve,
  Gauge,
  HeatmapCalendar,
  PriceChart,
  Sparkline,
} from "./index";

const meta: Meta = {
  title: "Design System/Charts",
};

export default meta;
type Story = StoryObj;

export const PriceAndEquity: Story = {
  render: () => (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
      <PriceChart
        title="NIFTYBEES — Daily Candles"
        subtitle="Dip-buy and skip markers overlaid"
        candles={SAMPLE_CANDLES}
        smas={SAMPLE_SMAS}
        markers={SAMPLE_MARKERS}
      />
      <EquityCurve
        title="Dip SIP vs Baseline"
        subtitle="Paper ledger cumulative value (₹)"
        data={SAMPLE_EQUITY_CURVE}
      />
    </div>
  ),
};

export const DiagnosticsAndCalendar: Story = {
  render: () => (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <HeatmapCalendar title="November 2026 SIP Decisions" days={SAMPLE_HEATMAP_DAYS} />
      <ConfusionMatrix title="Shadow Model Confusion Matrix" tp={94} fp={18} fn={21} tn={142} />
      <CalibrationCurve title="Probability Calibration" bins={SAMPLE_CALIBRATION_BINS} />
      <div className="flex flex-wrap items-center gap-4">
        <Gauge label="Daily Capital Deployed" value={68} max={100} unit="%" />
        <Gauge label="Max Drawdown Limit" value={88} max={100} unit="%" />
        <div className="rounded-panel border border-border bg-panel p-4">
          <div className="mb-2 text-label uppercase text-text-muted">Sparklines</div>
          <div className="flex items-center gap-4">
            <Sparkline data={[10, 11, 10.8, 12.1, 13.4]} tone="up" />
            <Sparkline data={[13.4, 12.8, 12.2, 11.9, 11.1]} tone="down" />
          </div>
        </div>
      </div>
    </div>
  ),
};

export const ChartStates: Story = {
  render: () => (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
      <EquityCurve title="Loading Equity Curve" data={[]} isLoading />
      <EquityCurve title="Empty Equity Curve" data={[]} />
    </div>
  ),
};
