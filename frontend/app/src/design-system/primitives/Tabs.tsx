import * as RadixTabs from "@radix-ui/react-tabs";
import { useLayoutEffect, useRef, useState, type ComponentPropsWithoutRef } from "react";

export const Tabs = RadixTabs.Root;

export function TabsList({
  className = "",
  children,
  ...props
}: ComponentPropsWithoutRef<typeof RadixTabs.List>) {
  const listRef = useRef<HTMLDivElement>(null);
  const [pill, setPill] = useState({ left: 0, width: 0 });

  useLayoutEffect(() => {
    const root = listRef.current;
    if (!root) return;
    const update = () => {
      const active = root.querySelector<HTMLElement>('[data-state="active"]');
      if (!active) return;
      setPill({ left: active.offsetLeft, width: active.offsetWidth });
    };
    update();
    const observer = new MutationObserver(update);
    observer.observe(root, { attributes: true, subtree: true, attributeFilter: ["data-state"] });
    return () => observer.disconnect();
  }, [children]);

  return (
    <RadixTabs.List
      ref={listRef}
      className={`relative inline-flex flex-wrap gap-1 border-b border-border ${className}`}
      {...props}
    >
      <span
        aria-hidden="true"
        className="pointer-events-none absolute bottom-0 h-0.5 bg-accent transition-transform duration-[var(--motion-base,220ms)]"
        style={{
          width: pill.width,
          transform: `translateX(${pill.left}px)`,
          transitionTimingFunction: "cubic-bezier(0.77, 0, 0.175, 1)",
        }}
      />
      {children}
    </RadixTabs.List>
  );
}

export function TabsTrigger({
  className = "",
  ...props
}: ComponentPropsWithoutRef<typeof RadixTabs.Trigger>) {
  return (
    <RadixTabs.Trigger
      className={`-mb-px min-h-[40px] border-b-2 border-transparent px-3 py-2 text-body font-medium text-text-muted transition-colors hover:text-text-heading data-[state=active]:text-text-heading ${className}`}
      {...props}
    />
  );
}

export function TabsContent({
  className = "",
  ...props
}: ComponentPropsWithoutRef<typeof RadixTabs.Content>) {
  return <RadixTabs.Content className={`pt-4 focus:outline-none ${className}`} {...props} />;
}
