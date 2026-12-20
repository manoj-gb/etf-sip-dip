import * as Dialog from "@radix-ui/react-dialog";
import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { useRef } from "react";
import { NavLink } from "react-router-dom";
import { Tooltip } from "../../design-system/primitives/Tooltip";
import { NAV_ITEMS, type NavItem } from "./navigation";

interface NavRailProps {
  expanded: boolean;
  onToggleExpand: () => void;
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

function RailLink({
  item,
  expanded,
  onNavigate,
}: {
  item: NavItem;
  expanded: boolean;
  onNavigate?: () => void;
}) {
  const Icon = item.icon;
  const link = (
    <NavLink
      to={item.path}
      end={item.path === "/"}
      onClick={onNavigate}
      aria-label={!expanded ? item.label : undefined}
      className={({ isActive }) =>
        `flex min-h-[40px] min-w-[40px] items-center gap-3 rounded-control px-2.5 py-2 text-body font-medium transition-colors ${
          isActive
            ? "bg-raised text-text-heading ring-1 ring-inset ring-accent"
            : "text-text-primary hover:bg-raised hover:text-text-heading"
        } ${!expanded ? "justify-center px-0" : ""}`
      }
    >
      <Icon className={`h-4 w-4 shrink-0 ${item.locked ? "text-warn" : ""}`} aria-hidden="true" />
      {expanded && (
        <span className="flex min-w-0 flex-1 items-center justify-between gap-2 truncate">
          <span className="truncate">{item.label}</span>
          {item.locked && (
            <span className="rounded-control border border-border px-1.5 py-0.5 text-label uppercase tracking-wide text-text-muted">
              Locked
            </span>
          )}
        </span>
      )}
    </NavLink>
  );
  if (!expanded) {
    return <Tooltip content={item.label}>{link}</Tooltip>;
  }
  return link;
}

export function NavRail({ expanded, onToggleExpand, mobileOpen, onCloseMobile }: NavRailProps) {
  const closeBtnRef = useRef<HTMLButtonElement>(null);
  const primaryItems = NAV_ITEMS.filter((item) => item.section === "primary");
  const utilityItems = NAV_ITEMS.filter((item) => item.section === "utility");

  return (
    <>
      {/* Desktop / Tablet fixed icon rail (56px collapsed, 220px expanded) */}
      <aside
        aria-label="Primary navigation"
        className={`sticky top-0 hidden h-svh shrink-0 flex-col border-r border-border bg-panel transition-[width] duration-150 sm:flex ${
          expanded ? "w-rail-expanded" : "w-rail"
        }`}
      >
        <div
          className={`flex h-topbar items-center border-b border-border px-3 ${
            expanded ? "justify-between" : "justify-center"
          }`}
        >
          {expanded && (
            <span className="font-display text-section font-bold tracking-tight text-text-heading">
              INSIDER
            </span>
          )}
          <button
            type="button"
            onClick={onToggleExpand}
            aria-label={expanded ? "Collapse navigation rail" : "Expand navigation rail"}
            aria-expanded={expanded}
            className="inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-control p-1.5 text-text-muted hover:bg-raised hover:text-text-heading"
          >
            {expanded ? (
              <ChevronLeft className="h-4 w-4" aria-hidden="true" />
            ) : (
              <ChevronRight className="h-4 w-4" aria-hidden="true" />
            )}
          </button>
        </div>

        <nav
          aria-label="Primary"
          className="flex flex-1 flex-col justify-between overflow-y-auto p-2"
        >
          <div className="space-y-1">
            {primaryItems.map((item) => (
              <RailLink key={item.id} item={item} expanded={expanded} />
            ))}
          </div>

          <div className="mt-4 space-y-1 border-t border-border pt-3">
            {utilityItems.map((item) => (
              <RailLink key={item.id} item={item} expanded={expanded} />
            ))}
            {expanded && (
              <a
                href="/"
                className="block rounded-control px-2.5 py-2 text-label font-medium text-accent-text hover:bg-raised hover:text-accent-hover"
              >
                Back to current console
              </a>
            )}
          </div>
        </nav>
      </aside>

      {/* Mobile bottom sheet drawer (< 640px) */}
      <Dialog.Root
        open={mobileOpen}
        onOpenChange={(next) => {
          if (!next) onCloseMobile();
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="fixed inset-0 z-40 bg-black/60 sm:hidden" />
          <Dialog.Content
            className="fixed inset-x-0 bottom-0 z-40 flex max-h-[80vh] flex-col rounded-t-panel border-t border-border bg-panel p-4 focus:outline-none sm:hidden"
            onOpenAutoFocus={(event) => {
              event.preventDefault();
              closeBtnRef.current?.focus();
            }}
          >
            <Dialog.Title className="sr-only">Navigation menu</Dialog.Title>
            <div className="mb-3 flex items-center justify-between border-b border-border pb-2">
              <span className="font-display text-section font-bold text-text-heading">INSIDER</span>
              <button
                ref={closeBtnRef}
                type="button"
                onClick={onCloseMobile}
                aria-label="Close navigation menu"
                className="inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-control p-1.5 text-text-muted hover:bg-raised hover:text-text-heading"
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </button>
            </div>
            <nav
              aria-label="Mobile navigation"
              className="min-h-0 flex-1 space-y-1 overflow-y-auto"
            >
              {primaryItems.map((item) => (
                <RailLink key={item.id} item={item} expanded={true} onNavigate={onCloseMobile} />
              ))}
              <div className="mt-3 space-y-1 border-t border-border pt-3">
                {utilityItems.map((item) => (
                  <RailLink key={item.id} item={item} expanded={true} onNavigate={onCloseMobile} />
                ))}
                <a
                  href="/"
                  className="block rounded-control px-2.5 py-2 text-body font-medium text-accent-text hover:bg-raised"
                >
                  Back to current console
                </a>
              </div>
            </nav>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </>
  );
}
