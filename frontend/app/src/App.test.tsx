import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";

describe("App", () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.removeAttribute("data-theme");
    window.history.pushState({}, "", "/app/");
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            mode: "paper",
            kill_switch: false,
            market_status: "open",
            now_ist: "2026-11-12T10:15:00+05:30",
            stale_data: false,
          }),
          { status: 200, headers: { "content-type": "application/json" } },
        ),
      ),
    );
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders the page heading, formatted INR examples, and a link back to the current console", () => {
    render(<App />);
    expect(screen.getByRole("heading", { level: 1, name: "INSIDER" })).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: /current console/i })[0]).toHaveAttribute(
      "href",
      "/",
    );
    expect(screen.getAllByText("Rs 1.4 Cr").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Rs 3.2 L").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Rs 12,34,567.89").length).toBeGreaterThan(0);
  });

  it("switches between dark and light themes via the top-bar toggle", async () => {
    const user = userEvent.setup();
    render(<App />);

    const darkBtn = screen.getByRole("button", { name: "Dark" });
    const lightBtn = screen.getByRole("button", { name: "Light" });
    expect(darkBtn).toHaveAttribute("aria-pressed", "true");
    expect(document.documentElement.dataset.theme).toBe("dark");

    await user.click(lightBtn);
    expect(lightBtn).toHaveAttribute("aria-pressed", "true");
    expect(document.documentElement.dataset.theme).toBe("light");
  });
});
