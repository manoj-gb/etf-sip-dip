import * as RadixSelect from "@radix-ui/react-select";
import { Check, ChevronDown } from "lucide-react";
import { useId } from "react";

export interface SelectOption {
  value: string;
  label: string;
}

export interface SelectProps {
  label?: string;
  "aria-label"?: string;
  placeholder?: string;
  value: string;
  onValueChange: (value: string) => void;
  options: readonly SelectOption[];
  disabled?: boolean;
  error?: string;
}

export function Select({
  label,
  "aria-label": ariaLabel,
  placeholder = "Select...",
  value,
  onValueChange,
  options,
  disabled,
  error,
}: SelectProps) {
  const id = useId();
  return (
    <div className="flex flex-col gap-1">
      {label && (
        <label htmlFor={id} className="text-label font-medium text-text-primary">
          {label}
        </label>
      )}
      <RadixSelect.Root value={value} onValueChange={onValueChange} disabled={disabled}>
        <RadixSelect.Trigger
          id={id}
          aria-label={ariaLabel}
          aria-invalid={error ? true : undefined}
          className={`inline-flex h-[34px] items-center justify-between gap-2 rounded-control border bg-raised px-2.5 text-control text-text-heading focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-55 ${
            error ? "border-down" : "border-border hover:border-border-strong"
          }`}
        >
          <RadixSelect.Value placeholder={placeholder} />
          <RadixSelect.Icon>
            <ChevronDown className="h-4 w-4 text-text-muted" aria-hidden="true" />
          </RadixSelect.Icon>
        </RadixSelect.Trigger>
        <RadixSelect.Portal>
          <RadixSelect.Content
            position="popper"
            sideOffset={4}
            className="z-50 min-w-[var(--radix-select-trigger-width)] overflow-hidden rounded-panel border border-border-strong bg-panel p-1 shadow-xl"
          >
            <RadixSelect.Viewport>
              {options.map((opt) => (
                <RadixSelect.Item
                  key={opt.value}
                  value={opt.value}
                  className="relative flex cursor-pointer select-none items-center rounded-control py-1.5 pl-7 pr-3 text-body text-text-primary outline-none data-[highlighted]:bg-raised data-[highlighted]:text-text-heading"
                >
                  <RadixSelect.ItemIndicator className="absolute left-2 inline-flex items-center">
                    <Check className="h-3.5 w-3.5 text-accent-text" aria-hidden="true" />
                  </RadixSelect.ItemIndicator>
                  <RadixSelect.ItemText>{opt.label}</RadixSelect.ItemText>
                </RadixSelect.Item>
              ))}
            </RadixSelect.Viewport>
          </RadixSelect.Content>
        </RadixSelect.Portal>
      </RadixSelect.Root>
      {error && (
        <p role="alert" className="text-label font-medium text-down">
          {error}
        </p>
      )}
    </div>
  );
}
