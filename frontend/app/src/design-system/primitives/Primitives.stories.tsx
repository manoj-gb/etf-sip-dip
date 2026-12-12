import type { Meta, StoryObj } from "@storybook/react-vite";
import { RefreshCw, Settings, Trash2 } from "lucide-react";
import { useState } from "react";
import {
  Badge,
  Button,
  ConfirmDialog,
  Drawer,
  EmptyState,
  ErrorState,
  IconButton,
  Input,
  Modal,
  NumberInput,
  SegmentedControl,
  Select,
  Skeleton,
  StaleBanner,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
  Toggle,
  Tooltip,
  useToast,
} from "./index";

const meta: Meta = {
  title: "Design System/Primitives",
};

export default meta;
type Story = StoryObj;

export const Buttons: Story = {
  render: () => (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <Button variant="primary">Primary</Button>
        <Button variant="secondary">Secondary</Button>
        <Button variant="ghost">Ghost</Button>
        <Button variant="danger">Danger</Button>
        <Button variant="primary" loading>
          Loading
        </Button>
        <Button variant="primary" disabled>
          Disabled
        </Button>
        <IconButton aria-label="Refresh data" variant="secondary">
          <RefreshCw className="h-4 w-4" />
        </IconButton>
        <IconButton aria-label="Delete plan" variant="danger">
          <Trash2 className="h-4 w-4" />
        </IconButton>
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <Button size="sm">Small</Button>
        <Button size="md">Medium</Button>
      </div>
    </div>
  ),
};

function FormControlsDemo() {
  const [planName, setPlanName] = useState("Core Nifty 50 Dip SIP");
  const [budget, setBudget] = useState("30000");
  const [category, setCategory] = useState("equity");
  const [shadowMode, setShadowMode] = useState(true);
  const [density, setDensity] = useState<"compact" | "comfortable">("compact");

  return (
    <div className="grid max-w-2xl grid-cols-1 gap-4 md:grid-cols-2">
      <Input
        label="Plan Name"
        value={planName}
        onChange={(e) => setPlanName(e.target.value)}
        helperText="Used in audit events and ledger reports"
      />
      <Input
        label="Webhook URL (Error state)"
        defaultValue="ftp://invalid"
        error="Must be an https:// URL"
      />
      <NumberInput
        label="Monthly Budget"
        value={budget}
        onValueChange={setBudget}
        helperText="Indian grouping applied on blur"
      />
      <Select
        label="Asset Category"
        value={category}
        onValueChange={setCategory}
        options={[
          { value: "equity", label: "Equity ETFs" },
          { value: "gold", label: "Gold ETFs" },
          { value: "debt", label: "Debt & Liquid" },
        ]}
      />
      <Toggle
        label="Shadow Mode"
        description="Score signals without gating real orders"
        checked={shadowMode}
        onCheckedChange={setShadowMode}
      />
      <div className="space-y-1">
        <span className="block text-label font-medium text-text-primary">Row Density</span>
        <SegmentedControl
          aria-label="Row density"
          value={density}
          onValueChange={setDensity}
          options={[
            { value: "compact", label: "Compact" },
            { value: "comfortable", label: "Comfortable" },
          ]}
        />
      </div>
    </div>
  );
}

export const FormControls: Story = {
  render: () => <FormControlsDemo />,
};

export const BadgesAndTabs: Story = {
  render: () => (
    <div className="space-y-6">
      <div className="flex flex-wrap gap-2">
        <Badge tone="neutral">NEUTRAL</Badge>
        <Badge tone="up">BUY</Badge>
        <Badge tone="down">DRAWDOWN</Badge>
        <Badge tone="warn">PAPER</Badge>
        <Badge tone="info">SHADOW</Badge>
        <Badge tone="accent">ACCENT</Badge>
      </div>
      <Tabs defaultValue="positions">
        <TabsList>
          <TabsTrigger value="positions">Positions (6)</TabsTrigger>
          <TabsTrigger value="orders">Orders (14)</TabsTrigger>
          <TabsTrigger value="audit">Audit</TabsTrigger>
        </TabsList>
        <TabsContent value="positions">
          <p className="text-body text-text-muted">Active ETF holdings in paper ledger.</p>
        </TabsContent>
        <TabsContent value="orders">
          <p className="text-body text-text-muted">Idempotent order trail.</p>
        </TabsContent>
        <TabsContent value="audit">
          <p className="text-body text-text-muted">Immutable append-only events.</p>
        </TabsContent>
      </Tabs>
    </div>
  ),
};

function OverlaysDemo() {
  const [modalOpen, setModalOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const { push } = useToast();

  return (
    <div className="flex flex-wrap items-center gap-3">
      <Button onClick={() => setModalOpen(true)}>Open Modal</Button>
      <Button variant="secondary" onClick={() => setDrawerOpen(true)}>
        Open Drawer
      </Button>
      <Tooltip content="Settings are versioned in PostgreSQL">
        <IconButton aria-label="Config tooltip" variant="ghost">
          <Settings className="h-4 w-4" />
        </IconButton>
      </Tooltip>
      <Button
        variant="ghost"
        onClick={() =>
          push({
            title: "Plan saved",
            description: "Config version v14 written to audit_events.",
            tone: "success",
          })
        }
      >
        Trigger Toast
      </Button>

      <Modal
        open={modalOpen}
        onOpenChange={setModalOpen}
        title="Dry-Run Summary"
        description="Preview decisions before writing to the paper ledger."
        footer={
          <>
            <Button variant="secondary" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button variant="primary" onClick={() => setModalOpen(false)}>
              Confirm
            </Button>
          </>
        }
      >
        <p className="text-body text-text-muted">
          2 ETFs eligible today: NIFTYBEES (60%) and JUNIORBEES (40%).
        </p>
      </Modal>

      <Drawer
        open={drawerOpen}
        onOpenChange={setDrawerOpen}
        title="Order Audit Snapshot"
        description="Immutable inputs stored alongside decision #412."
      >
        <p className="text-body text-text-muted">
          Every decision stores market quote timestamps, active config version, and cost breakdown.
        </p>
      </Drawer>
    </div>
  );
}

export const OverlaysAndToasts: Story = {
  render: () => <OverlaysDemo />,
};

export const States: Story = {
  render: () => (
    <div className="space-y-4">
      <StaleBanner
        message="Quotes refresh failed — showing last verified snapshot."
        lastUpdatedAt={new Date("2026-12-11T09:50:00Z")}
        onRetry={() => {}}
      />
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="rounded-panel border border-border bg-panel p-4">
          <Skeleton lines={3} />
        </div>
        <EmptyState
          title="No paper orders yet"
          description="Run today's dry-run or wait for the 15:00 IST decision window."
          actionLabel="Run Dry-Run"
          onAction={() => {}}
        />
        <ErrorState
          message="NSE quote adapter tripped its circuit breaker after 3 timeouts."
          correlationId="cid-9f81c2"
          onRetry={() => {}}
        />
      </div>
    </div>
  ),
};

function ConfirmDialogsDemo() {
  const [liveOpen, setLiveOpen] = useState(false);
  const [rollbackOpen, setRollbackOpen] = useState(false);
  return (
    <div className="flex flex-wrap gap-3">
      <Button variant="danger" onClick={() => setLiveOpen(true)}>
        Enable live mode (typed confirm)
      </Button>
      <Button variant="secondary" onClick={() => setRollbackOpen(true)}>
        Rollback config (standard confirm)
      </Button>
      <ConfirmDialog
        open={liveOpen}
        onOpenChange={setLiveOpen}
        title="Enable live trading mode?"
        description="Real orders will be submitted via DhanBroker."
        requiredPhrase="ENABLE LIVE"
        confirmLabel="Confirm live mode"
        onConfirm={() => setLiveOpen(false)}
      />
      <ConfirmDialog
        open={rollbackOpen}
        onOpenChange={setRollbackOpen}
        title="Rollback config to v13?"
        description="Creates version v15 with an immutable audit event."
        confirmLabel="Rollback"
        onConfirm={() => setRollbackOpen(false)}
      />
    </div>
  );
}

export const ConfirmDialogs: Story = {
  render: () => <ConfirmDialogsDemo />,
};
