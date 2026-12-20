import { CheckCircle2, Circle, History, ShieldAlert } from "lucide-react";
import { useMemo, useState } from "react";
import {
  Badge,
  buildDefaultConfigValues,
  Button,
  CONFIG_SCHEMA_FIXTURE,
  ConfigGroupForm,
  ConfirmDialog,
  DiffViewer,
  KeyValueList,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
  StickyActionBar,
  Timeline,
  useToast,
  type ConfigValue,
  type DiffEntry,
} from "../../design-system";
import { SAMPLE_CONFIG_DIFF, SAMPLE_TIMELINE_EVENTS } from "../gallery/fixtures";

const LIVE_CHECKLIST = [
  { id: "ip", label: "Static IP registered with Dhan", met: true },
  { id: "token", label: "Daily 08:30 IST token refresh job healthy", met: true },
  { id: "paper", label: "Minimum paper-trading days completed", met: true },
  { id: "ks", label: "Kill switch drill audited in app.audit_events", met: true },
] as const;

/**
 * Settings page (US2 + US4 + T013 / design.md section 5.10).
 * - Schema-driven ConfigField editor with live diff preview & discard
 * - Typed-phrase confirmation ("ENABLE LIVE") for live mode
 * - Explicit confirmation for config rollback
 */
export function SettingsPage() {
  const { push } = useToast();
  const [selectedGroupId, setSelectedGroupId] = useState<string>(CONFIG_SCHEMA_FIXTURE[0]!.id);
  const [defaults] = useState<Record<string, ConfigValue>>(() =>
    buildDefaultConfigValues(CONFIG_SCHEMA_FIXTURE),
  );
  const [draftValues, setDraftValues] = useState<Record<string, ConfigValue>>(() =>
    buildDefaultConfigValues(CONFIG_SCHEMA_FIXTURE),
  );
  const [liveDialogOpen, setLiveDialogOpen] = useState(false);
  const [rollbackDialogOpen, setRollbackDialogOpen] = useState(false);

  const selectedGroup =
    CONFIG_SCHEMA_FIXTURE.find((g) => g.id === selectedGroupId) ?? CONFIG_SCHEMA_FIXTURE[0]!;

  const pendingDiffs: DiffEntry[] = useMemo(() => {
    const diffs: DiffEntry[] = [];
    for (const [key, before] of Object.entries(defaults)) {
      const after = draftValues[key] ?? before;
      if (String(before) !== String(after)) {
        diffs.push({ path: key, before: String(before), after: String(after) });
      }
    }
    return diffs;
  }, [defaults, draftValues]);

  return (
    <div className="space-y-6 pb-20 sm:pb-0">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-page font-bold text-text-heading">Settings</h1>
          <p className="mt-1 text-body text-text-muted">
            Schema-driven configuration groups, live-mode readiness checklist, and audited
            rollbacks.
          </p>
        </div>
        <Badge tone="info">Config v14 · Paper default</Badge>
      </header>

      <Tabs defaultValue="live-checklist">
        <TabsList>
          <TabsTrigger value="editor">Editor</TabsTrigger>
          <TabsTrigger value="versions">Version history</TabsTrigger>
          <TabsTrigger value="import-export">Import / Export</TabsTrigger>
          <TabsTrigger value="broker-costs">Broker cost compare</TabsTrigger>
          <TabsTrigger value="live-checklist">Live checklist</TabsTrigger>
          <TabsTrigger value="audit">Audit log</TabsTrigger>
        </TabsList>

        <TabsContent value="editor">
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-4">
            <nav
              aria-label="Configuration groups"
              className="rounded-panel border border-border bg-panel p-2"
            >
              <ul className="space-y-0.5">
                {CONFIG_SCHEMA_FIXTURE.map((group) => (
                  <li key={group.id}>
                    <button
                      type="button"
                      onClick={() => setSelectedGroupId(group.id)}
                      aria-current={selectedGroup.id === group.id ? "true" : undefined}
                      className={`flex w-full items-center justify-between rounded-control px-3 py-1.5 text-left text-table font-medium transition-colors ${
                        selectedGroup.id === group.id
                          ? "bg-raised text-accent-text"
                          : "text-text-primary hover:bg-raised hover:text-text-heading"
                      }`}
                    >
                      <span>{group.title}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </nav>

            <section className="space-y-4 rounded-panel border border-border bg-panel p-4 lg:col-span-3">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-3">
                <h2 className="text-section font-semibold text-text-heading">
                  {selectedGroup.title} Configuration
                </h2>
                <div className="flex items-center gap-2">
                  {pendingDiffs.length > 0 && (
                    <Badge tone="warn">{pendingDiffs.length} unsaved change(s)</Badge>
                  )}
                  <Badge tone="neutral">Schema-driven</Badge>
                </div>
              </div>

              <ConfigGroupForm
                group={selectedGroup}
                values={draftValues}
                onChange={(key, next) =>
                  setDraftValues((prev) => ({
                    ...prev,
                    [key]: next,
                  }))
                }
              />

              {pendingDiffs.length > 0 && (
                <div className="space-y-3 border-t border-border pt-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-table text-text-muted">Live diff preview</p>
                    <div className="flex items-center gap-2">
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => {
                          setDraftValues(defaults);
                        }}
                      >
                        Discard
                      </Button>
                      <Button
                        size="sm"
                        variant="primary"
                        onClick={() =>
                          push({
                            tone: "info",
                            title: "Dry-run diff ready",
                            description: `${pendingDiffs.length} field(s) validated against schema.`,
                          })
                        }
                      >
                        Validate changes
                      </Button>
                    </div>
                  </div>
                  <DiffViewer entries={pendingDiffs} />
                </div>
              )}
            </section>
          </div>
        </TabsContent>

        <TabsContent value="versions">
          <div className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-panel border border-border bg-panel p-4">
              <div className="flex items-center gap-2.5">
                <History className="h-4 w-4 text-accent-text" aria-hidden="true" />
                <div>
                  <p className="text-body font-semibold text-text-heading">
                    Config v14 (Active) vs v13
                  </p>
                  <p className="text-label text-text-muted">
                    Rolling back creates a new version v15 preserving full immutable history.
                  </p>
                </div>
              </div>
              <Button variant="danger" size="sm" onClick={() => setRollbackDialogOpen(true)}>
                Rollback to v13
              </Button>
            </div>
            <DiffViewer entries={SAMPLE_CONFIG_DIFF} />
          </div>
        </TabsContent>

        <TabsContent value="import-export">
          <div className="rounded-panel border border-border bg-panel p-4 text-body text-text-muted">
            YAML configuration export/import with dry-run schema validation will connect to{" "}
            <code className="font-mono text-text-heading">PUT /api/v1/config?dry_run=true</code>.
          </div>
        </TabsContent>

        <TabsContent value="broker-costs">
          <KeyValueList
            items={[
              {
                label: "Dhan (Primary live target)",
                value: "₹0 ETF delivery · Free API",
                tone: "up",
              },
              { label: "Zerodha Kite (Alternate)", value: "₹0 delivery · ₹500/mo API" },
              { label: "Groww (Alternate)", value: "Delivery brokerage + ₹499/mo API" },
              {
                label: "PaperBroker (Default)",
                value: "Full statutory cost model applied",
                tone: "up",
              },
            ]}
          />
        </TabsContent>

        <TabsContent value="live-checklist">
          <section className="space-y-4 rounded-panel border border-border bg-panel p-5">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div className="flex items-start gap-2.5">
                <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-warn" aria-hidden="true" />
                <div>
                  <h2 className="text-section font-semibold text-text-heading">
                    Live Trading Readiness Checklist
                  </h2>
                  <p className="mt-0.5 text-label text-text-muted">
                    Default broker is always PaperBroker. Enabling live mode requires passing every
                    server-verified check and typing explicit confirmation.
                  </p>
                </div>
              </div>
              <Button variant="danger" onClick={() => setLiveDialogOpen(true)}>
                Enable live mode
              </Button>
            </div>

            <ul className="divide-y divide-border rounded-control border border-border bg-raised px-3">
              {LIVE_CHECKLIST.map((item) => (
                <li key={item.id} className="flex items-center justify-between gap-3 py-2.5">
                  <div className="flex items-center gap-2.5">
                    {item.met ? (
                      <CheckCircle2 className="h-4 w-4 text-up" aria-hidden="true" />
                    ) : (
                      <Circle className="h-4 w-4 text-text-muted" aria-hidden="true" />
                    )}
                    <span className="text-body text-text-primary">{item.label}</span>
                  </div>
                  <Badge tone={item.met ? "up" : "warn"}>{item.met ? "VERIFIED" : "PENDING"}</Badge>
                </li>
              ))}
            </ul>
          </section>
        </TabsContent>

        <TabsContent value="audit">
          <Timeline events={SAMPLE_TIMELINE_EVENTS} />
        </TabsContent>
      </Tabs>

      <ConfirmDialog
        open={liveDialogOpen}
        onOpenChange={setLiveDialogOpen}
        title="Enable live trading mode?"
        description="Real ETF delivery orders will be submitted to your configured broker once enabled."
        requiredPhrase="ENABLE LIVE"
        confirmLabel="Confirm live mode"
        tone="danger"
        onConfirm={() => {
          setLiveDialogOpen(false);
          push({
            tone: "warn",
            title: "Live mode confirmation previewed",
            description:
              "Dry-run skeleton only: PaperBroker stays active until explicit live-broker wiring.",
          });
        }}
      >
        <p>
          Server-side <code className="font-mono text-text-heading">GuardedBroker</code> still
          enforces kill switch, daily capital cap, and order idempotency.
        </p>
      </ConfirmDialog>

      <ConfirmDialog
        open={rollbackDialogOpen}
        onOpenChange={setRollbackDialogOpen}
        title="Rollback configuration to v13?"
        description="Restores v13 parameters as a new version v15 and appends an immutable audit event."
        confirmLabel="Rollback to v13"
        tone="danger"
        onConfirm={() => {
          setRollbackDialogOpen(false);
          push({
            tone: "success",
            title: "Rollback confirmation verified",
            description: "Skeleton preview only — no backend config version was modified.",
          });
        }}
      />

      {pendingDiffs.length > 0 && (
        <StickyActionBar>
          <Button
            variant="primary"
            size="sm"
            onClick={() =>
              push({
                tone: "info",
                title: "Dry-run diff ready",
                description: `${pendingDiffs.length} field(s) validated against schema.`,
              })
            }
          >
            Validate changes
          </Button>
        </StickyActionBar>
      )}
    </div>
  );
}
