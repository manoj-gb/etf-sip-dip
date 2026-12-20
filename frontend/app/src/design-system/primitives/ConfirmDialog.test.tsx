import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { holdToConfirm } from "../../test/hold";
import { ConfirmDialog } from "./ConfirmDialog";

describe("ConfirmDialog", () => {
  it("runs onConfirm after a hold and calls onOpenChange(false) on Cancel", async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn();
    const onOpenChange = vi.fn();

    render(
      <ConfirmDialog
        open
        onOpenChange={onOpenChange}
        title="Rollback config to v13?"
        description="Restores v13 as a new version v15 with a full audit entry."
        confirmLabel="Rollback"
        holdDurationMs={40}
        onConfirm={onConfirm}
      />,
    );

    await user.click(screen.getByRole("button", { name: "Cancel" }));
    expect(onOpenChange).toHaveBeenCalledWith(false);
    expect(onConfirm).not.toHaveBeenCalled();

    await holdToConfirm(screen.getByRole("button", { name: "Rollback" }), 70);
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it("blocks confirmation until requiredPhrase matches exactly (case-sensitive)", async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn();

    render(
      <ConfirmDialog
        open
        onOpenChange={() => {}}
        title="Enable live trading?"
        description="Real orders will be routed through DhanBroker."
        requiredPhrase="ENABLE LIVE"
        confirmLabel="Enable live mode"
        holdDurationMs={40}
        onConfirm={onConfirm}
      />,
    );

    const confirmBtn = screen.getByRole("button", { name: "Enable live mode" });
    expect(confirmBtn).toHaveAttribute("aria-disabled", "true");

    await holdToConfirm(confirmBtn, 70);
    expect(onConfirm).not.toHaveBeenCalled();

    const input = screen.getByLabelText("Type ENABLE LIVE to confirm");
    await user.type(input, "enable live");
    expect(confirmBtn).toHaveAttribute("aria-disabled", "true");

    await user.clear(input);
    await user.type(input, "ENABLE LIVE");
    expect(confirmBtn).not.toHaveAttribute("aria-disabled", "true");

    await holdToConfirm(confirmBtn, 70);
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it("prevents closing or duplicate confirmation while isPending is true", async () => {
    const user = userEvent.setup();
    const onConfirm = vi.fn();
    const onOpenChange = vi.fn();

    render(
      <ConfirmDialog
        open
        onOpenChange={onOpenChange}
        title="Release kill switch?"
        description="Resumes automated engine decisions."
        confirmLabel="Confirm"
        pendingLabel="Releasing..."
        holdDurationMs={40}
        isPending
        onConfirm={onConfirm}
      />,
    );

    const pendingBtn = screen.getByRole("button", { name: "Releasing..." });
    expect(pendingBtn).toHaveAttribute("aria-busy", "true");
    await user.click(pendingBtn);
    expect(onConfirm).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Cancel" })).toBeDisabled();
  });

  it("does not confirm when the hold is released early", async () => {
    const onConfirm = vi.fn();
    render(
      <ConfirmDialog
        open
        onOpenChange={() => {}}
        title="Release kill switch?"
        description="Resumes automated engine decisions."
        confirmLabel="Confirm"
        holdDurationMs={80}
        onConfirm={onConfirm}
      />,
    );
    const button = screen.getByRole("button", { name: "Confirm" });
    fireEvent.pointerDown(button);
    await new Promise((resolve) => window.setTimeout(resolve, 20));
    fireEvent.pointerUp(button);
    await new Promise((resolve) => window.setTimeout(resolve, 90));
    expect(onConfirm).not.toHaveBeenCalled();
  });
});
