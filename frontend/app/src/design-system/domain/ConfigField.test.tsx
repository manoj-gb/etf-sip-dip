import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it } from "vitest";
import {
  buildDefaultConfigValues,
  CONFIG_SCHEMA_FIXTURE,
  ConfigField,
  ConfigGroupForm,
  isSecretKey,
  type ConfigValue,
} from "./index";

describe("Schema-driven ConfigField & ConfigGroupForm", () => {
  it("renders typed controls from JSON schema, flags overrides, validates bounds, and resets to default", async () => {
    const user = userEvent.setup();
    const sipGroup = CONFIG_SCHEMA_FIXTURE[0]!;

    function Harness() {
      const [values, setValues] = useState<Record<string, ConfigValue>>(() =>
        buildDefaultConfigValues([sipGroup]),
      );
      return (
        <ConfigGroupForm
          group={sipGroup}
          values={values}
          onChange={(k, v) => setValues((prev) => ({ ...prev, [k]: v }))}
        />
      );
    }

    render(<Harness />);

    const carryInput = screen.getByLabelText("Max Carry Days");
    expect(carryInput).toHaveValue("5");
    expect(screen.queryByText(/Override/i)).not.toBeInTheDocument();

    // Update beyond maximum -> shows override badge + validation error
    await user.clear(carryInput);
    await user.type(carryInput, "30");
    expect(screen.getByText(/Override/i)).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(/Maximum allowed is 22/i);

    // Reset to default restores 5 and clears override badge & error
    await user.click(screen.getByRole("button", { name: /Reset to default/i }));
    expect(carryInput).toHaveValue("5");
    expect(screen.queryByText(/Override/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("renders boolean toggles and enforces read-only masking for secret keys", async () => {
    const user = userEvent.setup();
    const mlGroup = CONFIG_SCHEMA_FIXTURE.find((g) => g.id === "ml")!;

    function Harness() {
      const [values, setValues] = useState<Record<string, ConfigValue>>(() =>
        buildDefaultConfigValues([mlGroup]),
      );
      return (
        <ConfigGroupForm
          group={mlGroup}
          values={values}
          onChange={(k, v) => setValues((prev) => ({ ...prev, [k]: v }))}
        />
      );
    }

    render(<Harness />);

    expect(isSecretKey("ml.jev_api_key")).toBe(true);
    expect(screen.getByText(/Managed via environment secret/i)).toBeInTheDocument();
    expect(screen.queryByLabelText("Jev API Key")).not.toBeInTheDocument();

    const toggle = screen.getByRole("switch", { name: /Shadow Mode Only/i });
    expect(toggle).toHaveAttribute("aria-checked", "true");
    await user.click(toggle);
    expect(toggle).toHaveAttribute("aria-checked", "false");
    expect(screen.getByText(/Override/i)).toBeInTheDocument();
  });

  it("validates HH:MM time format on schedule ConfigField", () => {
    render(
      <ConfigField
        schema={{
          key: "schedule.decision_window_start",
          title: "Decision Window Start",
          type: "string",
          format: "time",
          default: "15:10",
        }}
        value="25:99"
        onChange={() => {}}
      />,
    );
    expect(screen.getByRole("alert")).toHaveTextContent(/Time must be between 00:00 and 23:59/i);
  });
});
