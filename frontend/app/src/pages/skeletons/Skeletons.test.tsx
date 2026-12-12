import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { ToastProvider } from "../../design-system/primitives/ToastProvider";
import { ThemeProvider } from "../../design-system/ThemeProvider";
import { EtfDetailPage } from "./ModuleSkeletons";
import { SettingsPage } from "./SettingsPage";
import { StrategyLabPage } from "./StrategyLabPage";

function wrap(ui: React.ReactElement) {
  return render(
    <MemoryRouter>
      <ThemeProvider>
        <ToastProvider>{ui}</ToastProvider>
      </ThemeProvider>
    </MemoryRouter>,
  );
}

describe("Route skeletons: Strategy Lab locked state & Settings safety confirmations", () => {
  it("StrategyLabPage renders unlock progress bar and prerequisites checklist instead of blank screen", () => {
    wrap(<StrategyLabPage currentHoldingsInr={140_000} unlockThresholdInr={300_000} />);

    expect(screen.getByRole("heading", { level: 1, name: "Strategy Lab" })).toBeInTheDocument();
    expect(screen.getByText("LOCKED")).toBeInTheDocument();
    const progress = screen.getByRole("progressbar", { name: /Strategy Lab unlock progress/i });
    expect(progress).toHaveAttribute("aria-valuenow", "140000");
    expect(progress).toHaveAttribute("aria-valuemax", "300000");
    expect(screen.getByText(/Prerequisites Checklist/i)).toBeInTheDocument();
    expect(screen.getByText(/ETF holdings threshold reached/i)).toBeInTheDocument();
  });

  it("SettingsPage requires typing ENABLE LIVE before confirming live mode and confirms rollback", async () => {
    const user = userEvent.setup();
    wrap(<SettingsPage />);

    // Live checklist tab is active by default
    await user.click(screen.getByRole("button", { name: "Enable live mode" }));
    const confirmLive = screen.getByRole("button", { name: "Confirm live mode" });
    expect(confirmLive).toHaveAttribute("aria-disabled", "true");

    await user.type(screen.getByLabelText("Type ENABLE LIVE to confirm"), "ENABLE LIVE");
    expect(confirmLive).not.toHaveAttribute("aria-disabled", "true");
    await user.click(confirmLive);
    expect(screen.getByText(/Live mode confirmation previewed/i)).toBeInTheDocument();

    // Version history tab exposes explicit rollback confirmation
    await user.click(screen.getByRole("tab", { name: "Version history" }));
    await user.click(screen.getByRole("button", { name: "Rollback to v13" }));
    expect(
      screen.getByRole("heading", { name: /Rollback configuration to v13/i }),
    ).toBeInTheDocument();
  });

  it("ETF detail labels skeleton candles as sample data for the URL symbol", () => {
    render(
      <MemoryRouter initialEntries={["/screener/GOLDBEES"]}>
        <ThemeProvider>
          <ToastProvider>
            <Routes>
              <Route path="/screener/:symbol" element={<EtfDetailPage />} />
            </Routes>
          </ToastProvider>
        </ThemeProvider>
      </MemoryRouter>,
    );
    expect(screen.getByRole("heading", { level: 1, name: "GOLDBEES" })).toBeInTheDocument();
    expect(screen.getByText(/Sample candles \(skeleton\)/i)).toBeInTheDocument();
    expect(screen.queryByText("GOLDBEES — Daily Candles & SMA")).not.toBeInTheDocument();
  });
});
