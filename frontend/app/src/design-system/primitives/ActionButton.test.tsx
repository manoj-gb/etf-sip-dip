import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ApiError } from "../../api/client";
import { ActionButton } from "./ActionButton";

describe("ActionButton", () => {
  it("shows pending label and aria-busy while pending, keeps focus, and ignores clicks/Enter/Space", async () => {
    const user = userEvent.setup();
    const onAction = vi.fn();

    const { rerender } = render(
      <ActionButton
        label="Place paper order"
        pendingLabel="Placing order..."
        isPending={false}
        onAction={onAction}
      />,
    );

    const button = screen.getByRole("button", { name: "Place paper order" });
    button.focus();
    expect(button).toHaveFocus();

    rerender(
      <ActionButton
        label="Place paper order"
        pendingLabel="Placing order..."
        isPending={true}
        isSlow={true}
        onAction={onAction}
      />,
    );

    expect(button).toHaveAttribute("aria-busy", "true");
    expect(button).toHaveAttribute("aria-disabled", "true");
    expect(button).toHaveFocus();
    expect(screen.getByText("Placing order...")).toBeVisible();
    expect(screen.getByText(/taking longer than usual/i)).toBeVisible();

    await user.click(button);
    await user.keyboard("{Enter}");
    await user.keyboard(" ");
    expect(onAction).not.toHaveBeenCalled();
  });

  it("displays inline error with correlation id and a Retry button when action fails", async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();

    render(
      <ActionButton
        label="Place paper order"
        pendingLabel="Placing order..."
        isPending={false}
        error={new ApiError(502, "Broker unavailable", "corr-xyz-99")}
        onAction={vi.fn()}
        onRetry={onRetry}
      />,
    );

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("Broker unavailable");
    expect(alert).toHaveTextContent("corr-xyz-99");

    await user.click(screen.getByRole("button", { name: "Retry" }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
