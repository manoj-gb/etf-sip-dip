import { RotateCcw, Shield } from "lucide-react";
import { Badge } from "../primitives/Badge";
import { Button } from "../primitives/Button";
import { Input, NumberInput } from "../primitives/Input";
import { Select } from "../primitives/Select";
import { Toggle } from "../primitives/Toggle";

export type ConfigValue = string | number | boolean;

export interface ConfigPropertySchema {
  key: string;
  title: string;
  description?: string;
  type: "string" | "integer" | "number" | "boolean";
  default: ConfigValue;
  enum?: readonly string[];
  minimum?: number;
  maximum?: number;
  format?: "time" | "currency-inr";
  unit?: string;
}

export interface ConfigGroupSchema {
  id: string;
  title: string;
  description?: string;
  properties: readonly ConfigPropertySchema[];
}

const SECRET_KEY_RE = /(password|secret|token|api_key|authorization)/i;

export function isSecretKey(key: string): boolean {
  return SECRET_KEY_RE.test(key);
}

export function validateConfigValue(
  schema: ConfigPropertySchema,
  value: ConfigValue,
): string | undefined {
  if (schema.type === "boolean") return undefined;

  if (schema.enum && !schema.enum.includes(String(value))) {
    return `Must be one of: ${schema.enum.join(", ")}`;
  }

  if (schema.format === "time") {
    if (!/^\d{2}:\d{2}$/.test(String(value))) {
      return "Use HH:MM (24-hour IST)";
    }
    const [hh, mm] = String(value).split(":").map(Number);
    if (hh < 0 || hh > 23 || mm < 0 || mm > 59) {
      return "Time must be between 00:00 and 23:59";
    }
  }

  if (schema.type === "integer" || schema.type === "number") {
    const raw = String(value).trim();
    if (!raw) return "Value is required";
    const num = Number(raw);
    if (!Number.isFinite(num)) return "Enter a valid number";
    if (schema.type === "integer" && !Number.isInteger(num)) {
      return "Must be a whole number";
    }
    if (schema.minimum !== undefined && num < schema.minimum) {
      return `Minimum allowed is ${schema.minimum}`;
    }
    if (schema.maximum !== undefined && num > schema.maximum) {
      return `Maximum allowed is ${schema.maximum}`;
    }
  }

  return undefined;
}

export interface ConfigFieldProps {
  schema: ConfigPropertySchema;
  value: ConfigValue;
  onChange: (next: ConfigValue) => void;
  disabled?: boolean;
}

/**
 * Schema-driven configuration row (FR-005 / T013).
 * Renders the appropriate typed input from JSON Schema metadata, flags overrides
 * vs defaults with a one-click reset, and enforces secret-key read-only redaction.
 */
export function ConfigField({ schema, value, onChange, disabled = false }: ConfigFieldProps) {
  const isSecret = isSecretKey(schema.key);
  const isOverridden = String(value) !== String(schema.default);
  const error = isSecret ? undefined : validateConfigValue(schema, value);

  return (
    <div
      data-config-key={schema.key}
      className="flex flex-col gap-3 rounded-control border border-border bg-raised/60 p-3 sm:flex-row sm:items-start sm:justify-between"
    >
      <div className="min-w-0 flex-1 space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-body font-medium text-text-heading">{schema.title}</span>
          <code className="font-mono text-label text-text-muted">{schema.key}</code>
          {isOverridden && !isSecret && (
            <Badge tone="warn">
              <span aria-hidden="true">●</span> Override
            </Badge>
          )}
        </div>
        {schema.description && <p className="text-label text-text-muted">{schema.description}</p>}
        {!isSecret && (
          <p className="text-label text-text-muted">
            Default:{" "}
            <span className="tabular-nums-mono font-medium text-text-primary">
              {String(schema.default)}
              {schema.unit ? ` ${schema.unit}` : ""}
            </span>
          </p>
        )}
      </div>

      <div className="flex w-full shrink-0 flex-col gap-2 sm:w-64">
        {isSecret ? (
          <div className="flex items-center gap-2 rounded-control border border-border bg-panel px-3 py-2 text-label text-text-muted">
            <Shield className="h-3.5 w-3.5 text-warn" aria-hidden="true" />
            <span>Managed via environment secret (masked)</span>
          </div>
        ) : schema.type === "boolean" ? (
          <Toggle
            label={schema.title}
            checked={Boolean(value)}
            onCheckedChange={(checked) => onChange(checked)}
            disabled={disabled}
          />
        ) : schema.enum ? (
          <Select
            aria-label={schema.title}
            value={String(value)}
            onValueChange={(next) => onChange(next)}
            options={schema.enum.map((opt) => ({ value: opt, label: opt }))}
            disabled={disabled}
            error={error}
          />
        ) : schema.format === "currency-inr" ? (
          <NumberInput
            aria-label={schema.title}
            value={String(value)}
            onValueChange={(next) => onChange(next)}
            disabled={disabled}
            error={error}
          />
        ) : (
          <Input
            aria-label={schema.title}
            type={schema.format === "time" ? "time" : "text"}
            inputMode={
              schema.type === "integer" || schema.type === "number" ? "decimal" : undefined
            }
            value={String(value)}
            onChange={(e) => {
              const raw = e.target.value;
              if (schema.type === "integer" || schema.type === "number") {
                const parsed = Number(raw);
                onChange(raw.trim() !== "" && Number.isFinite(parsed) ? parsed : raw);
              } else {
                onChange(raw);
              }
            }}
            disabled={disabled}
            error={error}
          />
        )}

        {isOverridden && !isSecret && (
          <Button
            size="sm"
            variant="ghost"
            disabled={disabled}
            onClick={() => onChange(schema.default)}
            className="self-start"
          >
            <RotateCcw className="h-3 w-3" aria-hidden="true" />
            Reset to default
          </Button>
        )}
      </div>
    </div>
  );
}

export interface ConfigGroupFormProps {
  group: ConfigGroupSchema;
  values: Record<string, ConfigValue>;
  onChange: (key: string, next: ConfigValue) => void;
  disabled?: boolean;
}

export function ConfigGroupForm({ group, values, onChange, disabled }: ConfigGroupFormProps) {
  return (
    <div className="space-y-3">
      {group.description && <p className="text-body text-text-muted">{group.description}</p>}
      {group.properties.map((prop) => (
        <ConfigField
          key={prop.key}
          schema={prop}
          value={values[prop.key] ?? prop.default}
          onChange={(next) => onChange(prop.key, next)}
          disabled={disabled}
        />
      ))}
    </div>
  );
}
