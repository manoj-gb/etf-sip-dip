import * as Switch from "@radix-ui/react-switch";
import { useId, useLayoutEffect, useRef, useState } from "react";

export interface ToggleProps {
  label: string;
  description?: string;
  checked: boolean;
  onCheckedChange: (checked: boolean) => void;
  disabled?: boolean;
}

export function Toggle({ label, description, checked, onCheckedChange, disabled }: ToggleProps) {
  const id = useId();
  return (
    <div className="flex items-center justify-between gap-3">
      <div>
        <label htmlFor={id} className="cursor-pointer text-body font-medium text-text-heading">
          {label}
        </label>
        {description && <p className="text-label text-text-muted">{description}</p>}
      </div>
      <Switch.Root
        id={id}
        checked={checked}
        onCheckedChange={onCheckedChange}
        disabled={disabled}
        className="relative inline-flex h-5 w-9 shrink-0 cursor-pointer items-center rounded-full border border-border bg-raised transition-colors data-[state=checked]:border-accent data-[state=checked]:bg-accent disabled:cursor-not-allowed disabled:opacity-55"
      >
        <Switch.Thumb className="block h-3.5 w-3.5 translate-x-0.5 rounded-full bg-text-heading transition-transform duration-[var(--motion-fast,150ms)] data-[state=checked]:translate-x-[18px] data-[state=checked]:bg-accent-fg motion-safe:active:scale-x-125" />
      </Switch.Root>
    </div>
  );
}

export interface SegmentedOption<T extends string> {
  value: T;
  label: string;
}

export interface SegmentedControlProps<T extends string> {
  "aria-label": string;
  value: T;
  onValueChange: (value: T) => void;
  options: readonly SegmentedOption<T>[];
}

export function SegmentedControl<T extends string>({
  "aria-label": ariaLabel,
  value,
  onValueChange,
  options,
}: SegmentedControlProps<T>) {
  const listRef = useRef<HTMLDivElement>(null);
  const [pill, setPill] = useState({ left: 0, width: 0 });

  useLayoutEffect(() => {
    const root = listRef.current;
    if (!root) return;
    const active = root.querySelector<HTMLElement>('[aria-checked="true"]');
    if (!active) return;
    setPill({ left: active.offsetLeft, width: active.offsetWidth });
  }, [value, options]);

  return (
    <div
      ref={listRef}
      role="radiogroup"
      aria-label={ariaLabel}
      className="relative inline-flex rounded-control border border-border bg-raised p-0.5"
    >
      <span
        aria-hidden="true"
        className="pointer-events-none absolute top-0.5 bottom-0.5 rounded-control bg-accent transition-transform duration-[var(--motion-base,220ms)]"
        style={{
          width: pill.width,
          transform: `translateX(${pill.left}px)`,
          transitionTimingFunction: "cubic-bezier(0.77, 0, 0.175, 1)",
        }}
      />
      {options.map((opt) => {
        const checked = opt.value === value;
        return (
          <button
            key={opt.value}
            type="button"
            role="radio"
            aria-checked={checked}
            onClick={() => onValueChange(opt.value)}
            className={`relative z-10 min-h-[40px] rounded-control px-2.5 py-1 text-label font-medium transition-colors ${
              checked ? "text-accent-fg" : "text-text-primary hover:bg-panel"
            }`}
          >
            {opt.label}
          </button>
        );
      })}
    </div>
  );
}
