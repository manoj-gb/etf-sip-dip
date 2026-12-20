import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { holdToConfirm } from "../../test/hold";
import { HoldToConfirm } from "./HoldToConfirm";

describe("HoldToConfirm", () => {
  it("does not fire when the hold ends early", async () => {
    const onConfirm = vi.fn();
    render(<HoldToConfirm label="Confirm" durationMs={80} onConfirm={onConfirm} />);
    const button = screen.getByRole("button", { name: "Confirm" });
    fireEvent.pointerDown(button);
    await new Promise((resolve) => window.setTimeout(resolve, 20));
    fireEvent.pointerUp(button);
    await new Promise((resolve) => window.setTimeout(resolve, 90));
    expect(onConfirm).not.toHaveBeenCalled();
  });

  it("fires once after a completed pointer hold", async () => {
    const onConfirm = vi.fn();
    render(<HoldToConfirm label="Confirm" durationMs={40} onConfirm={onConfirm} />);
    await holdToConfirm(screen.getByRole("button", { name: "Confirm" }), 70);
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it("fires once after a completed keyboard hold", async () => {
    const onConfirm = vi.fn();
    render(<HoldToConfirm label="Confirm" durationMs={40} onConfirm={onConfirm} />);
    const button = screen.getByRole("button", { name: "Confirm" });
    button.focus();
    fireEvent.keyDown(button, { key: " " });
    await new Promise((resolve) => window.setTimeout(resolve, 70));
    fireEvent.keyUp(button, { key: " " });
    expect(onConfirm).toHaveBeenCalledTimes(1);
  });

  it("ignores hold attempts while disabled", async () => {
    const onConfirm = vi.fn();
    render(
      <HoldToConfirm
        label="Confirm live mode"
        durationMs={40}
        disabled
        disabledReason='Type "ENABLE LIVE" to enable confirmation'
        onConfirm={onConfirm}
      />,
    );
    await holdToConfirm(screen.getByRole("button", { name: "Confirm live mode" }), 70);
    expect(onConfirm).not.toHaveBeenCalled();
  });
});
