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
    const sipGroup = CONFIG_SCHEMA_FIXTURE.find((g) => g.id === "dip_rules")!;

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

    const carryInput = screen.getByLabelText("Force Deploy Last N Days");
    expect(carryInput).toHaveValue("2");
    expect(screen.queryByText(/Override/i)).not.toBeInTheDocument();

    // Update beyond maximum -> shows override badge + validation error
    await user.clear(carryInput);
    await user.type(carryInput, "30");
    expect(screen.getByText(/Override/i)).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent(/Maximum allowed is 22/i);

    // Reset to default restores 2 and clears override badge & error
    await user.click(screen.getByRole("button", { name: /Reset to default/i }));
    expect(carryInput).toHaveValue("2");
    expect(screen.queryByText(/Override/i)).not.toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("gives enum Select controls an accessible name matching the field title", () => {
    const dipGroup = CONFIG_SCHEMA_FIXTURE.find((g) => g.id === "dip_rules")!;
    render(
      <ConfigGroupForm
        group={dipGroup}
        values={buildDefaultConfigValues([dipGroup])}
        onChange={() => {}}
      />,
    );
    expect(screen.getByRole("combobox", { name: "Dip Reference Price" })).toBeInTheDocument();
  });

  it("mirrors config-reference.md keys and defaults", () => {
    const byKey = Object.fromEntries(
      CONFIG_SCHEMA_FIXTURE.flatMap((group) =>
        group.properties.map((prop) => [prop.key, prop] as const),
      ),
    );
    expect(byKey["schedule.decision_window_start"]?.default).toBe("15:00");
    expect(byKey["schedule.order_cutoff"]?.default).toBe("15:20");
    expect(byKey["dip_rules.min_drop_pct"]?.default).toBe(0);
    expect(byKey["dip_rules.reference_price"]?.enum).toEqual([
      "prev_close",
      "open",
      "vwap",
      "sma_n",
    ]);
    expect(byKey["dip_rules.force_deploy_last_n_days"]?.default).toBe(2);
    expect(byKey["risk.max_inr_per_day"]?.default).toBe("100000");
    expect(byKey["ml.mode_per_model"]).toBeUndefined();
    expect(byKey["ml.mode_per_model.jev"]?.enum).toEqual(["off", "shadow", "gating"]);
    expect(byKey["ml.mode_per_model.jev"]?.default).toBe("shadow");
    expect(byKey["ml.mode_per_model.hgb"]?.default).toBe("shadow");
    expect(byKey["sip.max_carry_days"]).toBeUndefined();
    expect(byKey["risk.max_daily_order_inr"]).toBeUndefined();
    expect(byKey["ml.shadow_only"]).toBeUndefined();
  });

  it("renders secret masking and the Mode Per Model combobox", () => {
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

    expect(isSecretKey("TYPESAFE_API_KEY")).toBe(true);
    expect(screen.getByText(/Managed via environment secret/i)).toBeInTheDocument();
    expect(screen.queryByLabelText("Typesafe API Key")).not.toBeInTheDocument();

    expect(screen.getByRole("combobox", { name: "Jev mode" })).toBeInTheDocument();
    expect(screen.getByRole("combobox", { name: "Hgb mode" })).toBeInTheDocument();
    expect(screen.getByText(/Managed via environment secret/i)).toBeInTheDocument();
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

  it("lets the user type a decimal dip threshold without dropping the point", async () => {
    const user = userEvent.setup();
    const dipGroup = CONFIG_SCHEMA_FIXTURE.find((g) => g.id === "dip_rules")!;

    function Harness() {
      const [values, setValues] = useState<Record<string, ConfigValue>>(() =>
        buildDefaultConfigValues([dipGroup]),
      );
      return (
        <ConfigGroupForm
          group={dipGroup}
          values={values}
          onChange={(k, v) => setValues((prev) => ({ ...prev, [k]: v }))}
        />
      );
    }

    render(<Harness />);
    const dropInput = screen.getByLabelText("Minimum Dip Threshold");
    await user.clear(dropInput);
    await user.type(dropInput, "0.5");
    expect(dropInput).toHaveValue("0.5");
  });

  it("does not treat schedule.token_refresh as an environment secret", () => {
    const scheduleGroup = CONFIG_SCHEMA_FIXTURE.find((g) => g.id === "schedule")!;
    render(
      <ConfigGroupForm
        group={scheduleGroup}
        values={buildDefaultConfigValues([scheduleGroup])}
        onChange={() => {}}
      />,
    );
    expect(isSecretKey("schedule.token_refresh")).toBe(false);
    expect(isSecretKey("TYPESAFE_API_KEY")).toBe(true);
    expect(screen.getByLabelText("Broker Token Refresh (IST)")).toHaveValue("08:30");
  });
});
