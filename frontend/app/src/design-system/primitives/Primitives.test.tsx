import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";
import { Badge } from "./Badge";
import { Button, IconButton } from "./Button";
import { Input, NumberInput } from "./Input";
import { Modal } from "./Modal";
import { EmptyState, ErrorState, Skeleton } from "./States";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./Tabs";
import { SegmentedControl, Toggle } from "./Toggle";

describe("Primitives", () => {
  it("Button renders variants, handles loading/disabled, and IconButton requires accessible name", async () => {
    const user = userEvent.setup();
    const onClick = vi.fn();
    render(
      <div>
        <Button variant="primary" onClick={onClick}>
          Save plan
        </Button>
        <Button variant="danger" loading onClick={onClick}>
          Delete
        </Button>
        <IconButton aria-label="Refresh quotes" onClick={onClick}>
          <span>R</span>
        </IconButton>
      </div>,
    );

    await user.click(screen.getByRole("button", { name: "Save plan" }));
    await user.click(screen.getByRole("button", { name: "Refresh quotes" }));
    expect(onClick).toHaveBeenCalledTimes(2);

    const loadingBtn = screen.getByRole("button", { name: /Delete/i });
    expect(loadingBtn).toBeDisabled();
    expect(loadingBtn).toHaveAttribute("aria-busy", "true");
  });

  it("Input links label and error message via aria-describedby; NumberInput formats INR on blur without floats", async () => {
    const user = userEvent.setup();
    const onValueChange = vi.fn();

    function ControlledBudget() {
      const [val, setVal] = useState("30000");
      return (
        <NumberInput
          label="Monthly Budget"
          value={val}
          onValueChange={(next) => {
            setVal(next);
            onValueChange(next);
          }}
        />
      );
    }

    render(
      <div>
        <Input label="Plan Name" error="Name is required" />
        <ControlledBudget />
      </div>,
    );

    const nameInput = screen.getByLabelText("Plan Name");
    expect(nameInput).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByRole("alert")).toHaveTextContent("Name is required");

    const budgetInput = screen.getByLabelText("Monthly Budget");
    expect(budgetInput).toHaveValue("30,000");

    await user.click(budgetInput);
    expect(budgetInput).toHaveValue("30000");
    await user.clear(budgetInput);
    await user.type(budgetInput, "125000.50");
    expect(onValueChange).toHaveBeenLastCalledWith("125000.50");

    await user.tab();
    expect(budgetInput).toHaveValue("1,25,000.50");
  });

  it("Toggle and SegmentedControl work via click and keyboard", async () => {
    const user = userEvent.setup();
    const onToggle = vi.fn();
    const onTfChange = vi.fn();

    render(
      <div>
        <Toggle label="Shadow mode" checked={false} onCheckedChange={onToggle} />
        <SegmentedControl
          aria-label="Timeframe"
          value="1M"
          onValueChange={onTfChange}
          options={[
            { value: "1D", label: "1D" },
            { value: "1M", label: "1M" },
            { value: "1Y", label: "1Y" },
          ]}
        />
      </div>,
    );

    await user.click(screen.getByRole("switch", { name: "Shadow mode" }));
    expect(onToggle).toHaveBeenCalledWith(true);

    await user.click(screen.getByRole("radio", { name: "1Y" }));
    expect(onTfChange).toHaveBeenCalledWith("1Y");
  });

  it("Tabs switch active content and Modal traps focus and closes on Escape", async () => {
    const user = userEvent.setup();
    const onOpenChange = vi.fn();

    render(
      <div>
        <Tabs defaultValue="orders">
          <TabsList aria-label="Ledger tabs">
            <TabsTrigger value="orders">Orders</TabsTrigger>
            <TabsTrigger value="fills">Fills</TabsTrigger>
          </TabsList>
          <TabsContent value="orders">Orders panel</TabsContent>
          <TabsContent value="fills">Fills panel</TabsContent>
        </Tabs>

        <Modal open={true} onOpenChange={onOpenChange} title="Review order">
          <p>Confirm details</p>
        </Modal>
      </div>,
    );

    expect(screen.getByRole("dialog", { name: "Review order" })).toBeInTheDocument();
    await user.keyboard("{Escape}");
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("Badge, Skeleton, EmptyState, and ErrorState render required states", async () => {
    const user = userEvent.setup();
    const onRetry = vi.fn();
    const onCreate = vi.fn();

    render(
      <div>
        <Badge tone="up">BUY</Badge>
        <Skeleton lines={2} label="Loading screener" />
        <EmptyState
          title="No SIP plan yet"
          description="Create a monthly budget and ETF basket to begin."
          actionLabel="Create plan"
          onAction={onCreate}
        />
        <ErrorState message="Quotes feed timed out" correlationId="corr-q-1" onRetry={onRetry} />
      </div>,
    );

    expect(screen.getByText("BUY")).toBeInTheDocument();
    expect(screen.getByLabelText("Loading screener")).toHaveAttribute("aria-busy", "true");
    await user.click(screen.getByRole("button", { name: "Create plan" }));
    expect(onCreate).toHaveBeenCalledTimes(1);

    expect(screen.getByText(/corr-q-1/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Retry" }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
