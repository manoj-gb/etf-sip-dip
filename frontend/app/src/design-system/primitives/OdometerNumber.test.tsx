import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { OdometerNumber } from "./OdometerNumber";

describe("OdometerNumber", () => {
  it("exposes the full value to assistive tech and updates digits", () => {
    const { rerender } = render(<OdometerNumber value="Rs 10" />);
    expect(screen.getByText("Rs 10")).toBeInTheDocument();
    rerender(<OdometerNumber value="Rs 12" />);
    expect(screen.getByText("Rs 12")).toBeInTheDocument();
  });
});
