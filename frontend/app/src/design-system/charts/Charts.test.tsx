import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { ThemeProvider } from "../ThemeProvider";
import { ChartContainer } from "./ChartContainer";
import { ConfusionMatrix } from "./ConfusionMatrix";
import { Gauge } from "./Gauge";
import { HeatmapCalendar } from "./HeatmapCalendar";
import { Sparkline } from "./Sparkline";

describe("Charts and accessible table fallbacks", () => {
  it("ChartContainer toggles between visual chart and accessible data table", async () => {
    const user = userEvent.setup();
    render(
      <ThemeProvider>
        <ChartContainer
          title="Portfolio Equity Curve"
          tableHeaders={["Date", "Value"]}
          tableRows={[["2026-11-12", "Rs 1.4 Cr"]]}
        >
          <div data-testid="chart-canvas">Visual chart</div>
        </ChartContainer>
      </ThemeProvider>,
    );

    expect(screen.getByTestId("chart-canvas")).toBeInTheDocument();
    const toggle = screen.getByRole("button", { name: /View as table/i });
    await user.click(toggle);

    expect(screen.queryByTestId("chart-canvas")).not.toBeInTheDocument();
    expect(screen.getByRole("table")).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "Rs 1.4 Cr" })).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /View as chart/i }));
    expect(screen.getByTestId("chart-canvas")).toBeInTheDocument();
  });

  it("HeatmapCalendar displays letter indicators alongside color and supports table fallback", async () => {
    const user = userEvent.setup();
    render(
      <ThemeProvider>
        <HeatmapCalendar
          title="November 2026 SIP Activity"
          days={[
            { date: "2026-11-10", status: "skip", note: "Up day" },
            { date: "2026-11-12", status: "buy", amountInr: "6000", note: "Dip -0.8%" },
            { date: "2026-11-15", status: "holiday", note: "NSE Holiday" },
          ]}
        />
      </ThemeProvider>,
    );

    expect(screen.getAllByText("B").length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText("S").length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText("H").length).toBeGreaterThanOrEqual(2);

    await user.click(screen.getByRole("button", { name: /View as table/i }));
    expect(screen.getByRole("cell", { name: "Dip -0.8%" })).toBeInTheDocument();
  });

  it("ConfusionMatrix, Gauge, and Sparkline expose accessible semantics", () => {
    render(
      <ThemeProvider>
        <div>
          <ConfusionMatrix title="LogReg Shadow Matrix" tp={42} fp={8} fn={10} tn={60} />
          <Gauge label="Carry Deployed" value={68} max={100} unit="%" />
          <Sparkline data={[100, 102, 101, 108]} ariaLabel="NIFTYBEES 7-day trend" />
        </div>
      </ThemeProvider>,
    );

    expect(screen.getByRole("table", { name: /LogReg Shadow Matrix/i })).toBeInTheDocument();
    expect(screen.getByText("42")).toBeInTheDocument();

    const meter = screen.getByRole("meter", { name: "Carry Deployed" });
    expect(meter).toHaveAttribute("aria-valuenow", "68");
    expect(meter).toHaveAttribute("aria-valuemax", "100");

    expect(screen.getByRole("img", { name: "NIFTYBEES 7-day trend" })).toBeInTheDocument();
  });
});
