import { forwardRef, useId, useState, type InputHTMLAttributes } from "react";
import { formatIndianGrouping } from "../../lib/format";

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  helperText?: string;
  error?: string;
}

export const Input = forwardRef<HTMLInputElement, InputProps>(function Input(
  { label, helperText, error, id, className = "", ...rest },
  ref,
) {
  const autoId = useId();
  const inputId = id ?? autoId;
  const errorId = `${inputId}-error`;
  const helpId = `${inputId}-help`;
  const describedBy =
    [error ? errorId : null, helperText ? helpId : null].filter(Boolean).join(" ") || undefined;

  return (
    <div className="flex flex-col gap-1">
      {label && (
        <label htmlFor={inputId} className="text-label font-medium text-text-primary">
          {label}
        </label>
      )}
      <input
        ref={ref}
        id={inputId}
        aria-invalid={error ? true : undefined}
        aria-describedby={describedBy}
        className={`h-[34px] rounded-control border bg-raised px-2.5 text-control text-text-heading placeholder:text-text-muted focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-55 ${
          error ? "border-down" : "border-border hover:border-border-strong"
        } ${className}`}
        {...rest}
      />
      {helperText && !error && (
        <p id={helpId} className="text-label text-text-muted">
          {helperText}
        </p>
      )}
      {error && (
        <p id={errorId} role="alert" className="text-label font-medium text-down">
          {error}
        </p>
      )}
    </div>
  );
});

export interface NumberInputProps extends Omit<
  InputHTMLAttributes<HTMLInputElement>,
  "type" | "value" | "onChange"
> {
  label?: string;
  helperText?: string;
  error?: string;
  /** Exact decimal rupee string (never float). */
  value: string;
  onValueChange: (next: string) => void;
  prefix?: string;
}

function formatGroupedDecimalString(raw: string): string {
  const clean = raw.replace(/,/g, "").trim();
  if (!clean) return "";
  const match = /^([+-])?(\d+)(?:\.(\d*))?$/.exec(clean);
  if (!match) return raw;
  const sign = match[1] === "-" ? "-" : "";
  const intGrouped = formatIndianGrouping(match[2]);
  return match[3] !== undefined ? `${sign}${intGrouped}.${match[3]}` : `${sign}${intGrouped}`;
}

/**
 * INR-aware numeric input that keeps exact decimal strings (never float)
 * and displays Indian grouping (e.g., 12,34,567) when blurred.
 */
export function NumberInput({
  label,
  helperText,
  error,
  value,
  onValueChange,
  prefix = "Rs",
  id,
  className = "",
  onFocus,
  onBlur,
  ...rest
}: NumberInputProps) {
  const autoId = useId();
  const inputId = id ?? autoId;
  const [focused, setFocused] = useState(false);

  const displayed = focused ? value : formatGroupedDecimalString(value);

  return (
    <div className="flex flex-col gap-1">
      {label && (
        <label htmlFor={inputId} className="text-label font-medium text-text-primary">
          {label}
        </label>
      )}
      <div className="relative flex items-center">
        {prefix && (
          <span
            aria-hidden="true"
            className="pointer-events-none absolute left-2.5 text-label text-text-muted"
          >
            {prefix}
          </span>
        )}
        <input
          id={inputId}
          type="text"
          inputMode="decimal"
          value={displayed}
          aria-invalid={error ? true : undefined}
          onFocus={(e) => {
            setFocused(true);
            onFocus?.(e);
          }}
          onBlur={(e) => {
            setFocused(false);
            onBlur?.(e);
          }}
          onChange={(e) => {
            const stripped = e.target.value.replace(/,/g, "");
            if (stripped === "" || /^[+-]?\d*\.?\d*$/.test(stripped)) {
              onValueChange(stripped);
            }
          }}
          className={`tabular-nums-mono h-[34px] w-full rounded-control border bg-raised pr-2.5 text-right text-control text-text-heading placeholder:text-text-muted focus:border-accent focus:outline-none disabled:cursor-not-allowed disabled:opacity-55 ${
            prefix ? "pl-8" : "pl-2.5"
          } ${error ? "border-down" : "border-border hover:border-border-strong"} ${className}`}
          {...rest}
        />
      </div>
      {helperText && !error && <p className="text-label text-text-muted">{helperText}</p>}
      {error && (
        <p role="alert" className="text-label font-medium text-down">
          {error}
        </p>
      )}
    </div>
  );
}
