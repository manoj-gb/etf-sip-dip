import "@testing-library/jest-dom/vitest";
import { vi } from "vitest";

Object.defineProperty(window, "matchMedia", {
  writable: true,
  configurable: true,
  value: (query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: () => {},
    removeListener: () => {},
    addEventListener: () => {},
    removeEventListener: () => {},
    dispatchEvent: () => false,
  }),
});

vi.mock("lightweight-charts", () => {
  const series = { setData: () => {} };
  const chart = {
    addSeries: () => series,
    timeScale: () => ({ fitContent: () => {} }),
    applyOptions: () => {},
    remove: () => {},
  };
  return {
    createChart: () => chart,
    ColorType: { Solid: "solid" },
    CandlestickSeries: "candles",
    LineSeries: "line",
    createSeriesMarkers: () => {},
  };
});
