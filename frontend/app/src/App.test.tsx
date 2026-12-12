import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";
import { App } from "./App";

describe("App", () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.removeAttribute("data-theme");
  });

  it("renders the page heading, formatted INR examples, and a link back to the current console", () => {
    render(<App />);
    expect(screen.getByRole("heading", { level: 1, name: "INSIDER" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /current console/i })).toHaveAttribute("href", "/");
    expect(screen.getAllByText("Rs 1.4 Cr").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Rs 3.2 L").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Rs 12,34,567.89").length).toBeGreaterThan(0);
  });

  it("switches between dark and light themes via the toggle", async () => {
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
