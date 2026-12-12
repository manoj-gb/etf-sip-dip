import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import { NavRail } from "./NavRail";

describe("NavRail mobile dialog focus containment", () => {
  it("keeps Tab focus inside the mobile navigation dialog while it is open", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <NavRail expanded onToggleExpand={() => {}} mobileOpen onCloseMobile={vi.fn()} />
      </MemoryRouter>,
    );

    const dialog = screen.getByRole("dialog", { name: "Navigation menu" });
    expect(screen.getByRole("button", { name: "Close navigation menu" })).toHaveFocus();

    for (let i = 0; i < 24; i += 1) {
      await user.tab();
      expect(dialog.contains(document.activeElement)).toBe(true);
    }

    await user.tab({ shift: true });
    expect(dialog.contains(document.activeElement)).toBe(true);
  });
});
