import { Loader2 } from "lucide-react";
import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
export type ButtonSize = "sm" | "md";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
}

const VARIANT_CLASS: Record<ButtonVariant, string> = {
  primary: "bg-accent text-accent-fg border-transparent hover:bg-accent-surface-hover",
  secondary:
    "bg-raised text-text-primary border-border hover:border-border-strong hover:text-text-heading",
  ghost:
    "bg-transparent text-text-primary border-transparent hover:bg-raised hover:text-text-heading",
  danger: "bg-danger-surface text-accent-fg border-transparent hover:opacity-90",
};

const SIZE_CLASS: Record<ButtonSize, string> = {
  sm: "min-h-[40px] px-2.5 py-1 text-table",
  md: "min-h-[40px] px-3.5 py-1.5 text-control",
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  {
    variant = "secondary",
    size = "md",
    loading = false,
    disabled,
    className = "",
    children,
    ...rest
  },
  ref,
) {
  return (
    <button
      ref={ref}
      type="button"
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={`relative inline-flex items-center justify-center gap-2 overflow-hidden rounded-control border font-medium transition-[color,background-color,border-color,opacity,transform] duration-[var(--motion-fast,150ms)] disabled:cursor-not-allowed disabled:opacity-55 ${VARIANT_CLASS[variant]} ${SIZE_CLASS[size]} ${className}`}
      {...rest}
    >
      {loading && (
        <span
          aria-hidden="true"
          className="absolute inset-y-0 left-0 w-full origin-left scale-x-100 bg-white/15"
        />
      )}
      {loading && <Loader2 className="relative h-3.5 w-3.5 animate-spin" aria-hidden="true" />}
      <span className="relative">{children}</span>
    </button>
  );
});

export interface IconButtonProps extends Omit<
  ButtonHTMLAttributes<HTMLButtonElement>,
  "aria-label"
> {
  "aria-label": string;
  variant?: ButtonVariant;
  children: ReactNode;
}

export const IconButton = forwardRef<HTMLButtonElement, IconButtonProps>(function IconButton(
  { variant = "ghost", className = "", children, ...rest },
  ref,
) {
  return (
    <button
      ref={ref}
      type="button"
      className={`inline-flex h-10 w-10 items-center justify-center rounded-control border transition-colors disabled:cursor-not-allowed disabled:opacity-55 ${VARIANT_CLASS[variant]} ${className}`}
      {...rest}
    >
      {children}
    </button>
  );
});
