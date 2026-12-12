import {
  Activity,
  BarChart3,
  BookOpen,
  CalendarClock,
  FlaskConical,
  LayoutDashboard,
  LayoutGrid,
  Lock,
  Palette,
  ReceiptText,
  Search,
  Settings,
  type LucideIcon,
} from "lucide-react";

export interface NavItem {
  id: string;
  label: string;
  path: string;
  icon: LucideIcon;
  locked?: boolean;
  section: "primary" | "utility";
}

/**
 * Exact rail order from specs/006-ui-design-system/design.md section 4.
 */
export const NAV_ITEMS: readonly NavItem[] = [
  {
    id: "overview",
    label: "Overview",
    path: "/overview",
    icon: LayoutDashboard,
    section: "primary",
  },
  { id: "screener", label: "Screener", path: "/screener", icon: Search, section: "primary" },
  { id: "sip-plan", label: "SIP Plan", path: "/sip-plan", icon: CalendarClock, section: "primary" },
  { id: "journal", label: "Journal", path: "/journal", icon: BookOpen, section: "primary" },
  { id: "ledger", label: "Ledger", path: "/ledger", icon: ReceiptText, section: "primary" },
  {
    id: "model-lab",
    label: "Model Lab",
    path: "/model-lab",
    icon: FlaskConical,
    section: "primary",
  },
  { id: "backtests", label: "Backtests", path: "/backtests", icon: BarChart3, section: "primary" },
  {
    id: "strategy-lab",
    label: "Strategy Lab",
    path: "/strategy-lab",
    icon: Lock,
    locked: true,
    section: "primary",
  },
  { id: "settings", label: "Settings", path: "/settings", icon: Settings, section: "primary" },
  {
    id: "gallery",
    label: "Gallery",
    path: "/gallery",
    icon: LayoutGrid,
    section: "utility",
  },
  {
    id: "playground",
    label: "Action Demo",
    path: "/playground",
    icon: Activity,
    section: "utility",
  },
  { id: "tokens", label: "Tokens", path: "/", icon: Palette, section: "utility" },
];
