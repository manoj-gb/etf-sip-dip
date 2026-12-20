import { useEffect, useState, type ReactNode } from "react";

function useNarrow(): boolean {
  const [narrow, setNarrow] = useState(false);
  useEffect(() => {
    if (typeof window.matchMedia !== "function") return;
    const media = window.matchMedia("(max-width: 639px)");
    const update = () => setNarrow(media.matches);
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);
  return narrow;
}

export function StickyActionBar({ children }: { children: ReactNode }) {
  const narrow = useNarrow();
  if (!narrow) return null;
  return (
    <div className="fixed inset-x-0 bottom-0 z-30 border-t border-border bg-panel p-3">
      <div className="mx-auto flex max-w-content flex-wrap items-center gap-2">{children}</div>
    </div>
  );
}
