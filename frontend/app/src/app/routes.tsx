import { Route, Routes } from "react-router-dom";
import { TokenPreview } from "../design-system/TokenPreview";
import { GalleryPage } from "../pages/gallery/GalleryPage";
import { AsyncPlaygroundPage } from "../pages/playground/AsyncPlaygroundPage";
import {
  BacktestsPage,
  EtfDetailPage,
  JournalPage,
  LedgerPage,
  ModelLabPage,
  OverviewPage,
  ScreenerPage,
  SipPlanPage,
} from "../pages/skeletons/ModuleSkeletons";
import { SettingsPage } from "../pages/skeletons/SettingsPage";
import { StrategyLabPage } from "../pages/skeletons/StrategyLabPage";
import { AppShell } from "./shell/AppShell";

function NotFoundRoute() {
  return (
    <section className="rounded-panel border border-border bg-panel p-6">
      <h1 className="font-display text-page font-bold text-text-heading">Page not found</h1>
      <p className="mt-2 text-body text-text-muted">
        Use the navigation rail or Ctrl+K to jump to a module.
      </p>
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
        <Route path="/overview" element={<OverviewPage />} />
        <Route path="/screener" element={<ScreenerPage />} />
        <Route path="/screener/:symbol" element={<EtfDetailPage />} />
        <Route path="/sip-plan" element={<SipPlanPage />} />
        <Route path="/journal" element={<JournalPage />} />
        <Route path="/ledger" element={<LedgerPage />} />
        <Route path="/model-lab" element={<ModelLabPage />} />
        <Route path="/backtests" element={<BacktestsPage />} />
        <Route path="/strategy-lab" element={<StrategyLabPage />} />
        <Route path="/settings" element={<SettingsPage />} />
        <Route path="*" element={<NotFoundRoute />} />
      </Routes>
    </AppShell>
  );
}
