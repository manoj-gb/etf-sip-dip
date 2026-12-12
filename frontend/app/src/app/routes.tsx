import { Route, Routes } from "react-router-dom";
import { TokenPreview } from "../design-system/TokenPreview";
import { GalleryPage } from "../pages/gallery/GalleryPage";
import { AsyncPlaygroundPage } from "../pages/playground/AsyncPlaygroundPage";
import { AppShell } from "./shell/AppShell";

function PlaceholderRoute({ title, note }: { title: string; note: string }) {
  return (
    <section className="rounded-panel border border-border bg-panel p-6">
      <h1 className="font-display text-page font-bold text-text-heading">{title}</h1>
      <p className="mt-2 text-body text-text-muted">{note}</p>
    </section>
  );
}

export function AppRoutes() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<TokenPreview />} />
        <Route path="/gallery" element={<GalleryPage />} />
        <Route path="/playground" element={<AsyncPlaygroundPage />} />
        <Route
          path="/overview"
          element={<PlaceholderRoute title="Overview" note="Route skeleton arrives in Phase 5." />}
        />
        <Route
          path="/screener"
          element={<PlaceholderRoute title="Screener" note="Route skeleton arrives in Phase 5." />}
        />
        <Route
          path="/sip-plan"
          element={<PlaceholderRoute title="SIP Plan" note="Route skeleton arrives in Phase 5." />}
        />
        <Route
          path="/journal"
          element={
            <PlaceholderRoute title="Decision Journal" note="Route skeleton arrives in Phase 5." />
          }
        />
        <Route
          path="/ledger"
          element={
            <PlaceholderRoute title="Orders & Ledger" note="Route skeleton arrives in Phase 5." />
          }
        />
        <Route
          path="/model-lab"
          element={<PlaceholderRoute title="Model Lab" note="Route skeleton arrives in Phase 5." />}
        />
        <Route
          path="/backtests"
          element={<PlaceholderRoute title="Backtests" note="Route skeleton arrives in Phase 5." />}
        />
        <Route
          path="/strategy-lab"
          element={
            <PlaceholderRoute
              title="Strategy Lab (Locked)"
              note="Locked progress bar & prerequisites checklist arrive in Phase 5."
            />
          }
        />
        <Route
          path="/settings"
          element={<PlaceholderRoute title="Settings" note="Route skeleton arrives in Phase 5." />}
        />
        <Route
          path="*"
          element={
            <PlaceholderRoute
              title="Page not found"
              note="Use the navigation rail or Ctrl+K to jump to a module."
            />
          }
        />
      </Routes>
    </AppShell>
  );
}
