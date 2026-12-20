import { fireEvent } from "@testing-library/react";

/** Completes a hold-to-confirm control. Default wait covers ui.hold_confirm_ms. */
export async function holdToConfirm(button: HTMLElement, durationMs = 1100): Promise<void> {
  fireEvent.pointerDown(button);
  await new Promise((resolve) => {
    window.setTimeout(resolve, durationMs);
  });
  fireEvent.pointerUp(button);
}
