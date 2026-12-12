/**
 * Money, percentage, and IST formatting utilities.
 *
 * Project rule: Money is NEVER processed as floating point. All INR/paise formatting uses
 * pure decimal-string and BigInt integer arithmetic so arbitrarily large rupee amounts
 * never suffer IEEE-754 rounding drift.
 */

export type SignalDirection = "up" | "down" | "flat";

export interface InrFormatOptions {
  /** Number of decimal places. When omitted, shows 0 for whole rupees and 2 otherwise. */
  decimals?: number;
  /** Currency prefix. Defaults to "Rs ". */
  symbol?: string;
  /** Prepend "+" for positive non-zero values. */
  signed?: boolean;
}

export interface CompactInrOptions {
  /** Max decimals for Lakh/Crore display (trailing zeros trimmed). Defaults to 2. */
  maxDecimals?: number;
  symbol?: string;
  signed?: boolean;
}

export interface PercentFormatOptions {
  decimals?: number;
  showSign?: boolean;
  showArrow?: boolean;
}

export interface SignedDelta {
  text: string;
  direction: SignalDirection;
  ariaLabel: string;
}

export interface MarketScheduleConfig {
  timezone: string;
  open: string; // HH:MM
  decisionWindowStart: string; // HH:MM
  orderCutoff: string; // HH:MM
  close: string; // HH:MM
}

export type MarketStatus = "closed" | "open" | "decision_window" | "post_cutoff";

export const DEFAULT_MARKET_SCHEDULE: MarketScheduleConfig = {
  timezone: "Asia/Kolkata",
  open: "09:15",
  decisionWindowStart: "15:00",
  orderCutoff: "15:20",
  close: "15:30",
};

const DECIMAL_RE = /^([+-])?(?:(\d+)(?:\.(\d*))?|\.(\d+))$/;
const NA = "n/a";

interface ParsedDecimal {
  negative: boolean;
  intDigits: string;
  fracDigits: string;
}

function parseDecimalString(raw: string): ParsedDecimal | null {
  const trimmed = raw.trim();
  const match = DECIMAL_RE.exec(trimmed);
  if (!match) return null;
  const sign = match[1];
  const intPart = (match[2] ?? "0").replace(/^0+(?=\d)/, "");
  const fracPart = match[3] ?? match[4] ?? "";
  return {
    negative: sign === "-",
    intDigits: intPart,
    fracDigits: fracPart,
  };
}

/**
 * Scales a parsed decimal by 10^scale and rounds half-up to a non-negative BigInt magnitude.
 */
function roundMagnitudeToScale(parsed: ParsedDecimal, scale: number): bigint {
  const frac = parsed.fracDigits;
  if (scale <= 0) {
    let base = BigInt(parsed.intDigits);
    const nextDigit = frac.length > 0 ? Number(frac[0]) : 0;
    if (nextDigit >= 5) base += 1n;
    return base;
  }
  const padded = frac.padEnd(scale + 1, "0");
  const kept = padded.slice(0, scale);
  const roundDigit = Number(padded[scale]);
  let scaled = BigInt(parsed.intDigits + kept);
  if (roundDigit >= 5) {
    scaled += 1n;
  }
  return scaled;
}

/**
 * Groups an unsigned integer digit string using Indian numbering: last 3 digits, then pairs of 2.
 * Example: "1234567" -> "12,34,567".
 */
export function formatIndianGrouping(unsignedDigits: string): string {
  const clean = unsignedDigits.replace(/^0+(?=\d)/, "");
  if (clean.length <= 3) return clean;
  const lastThree = clean.slice(-3);
  const rest = clean.slice(0, -3);
  const groupedRest = rest.replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  return `${groupedRest},${lastThree}`;
}

function formatScaledUnits(
  magnitude: bigint,
  scale: number,
  negative: boolean,
  symbol: string,
  signed: boolean,
  trimTrailingZeros: boolean,
): string {
  const isZero = magnitude === 0n;
  const signPrefix = isZero ? "" : negative ? "-" : signed ? "+" : "";
  const factor = 10n ** BigInt(scale);
  const intPart = (magnitude / factor).toString();
  const grouped = formatIndianGrouping(intPart);

  if (scale === 0) {
    return `${signPrefix}${symbol}${grouped}`;
  }

  let fracPart = (magnitude % factor).toString().padStart(scale, "0");
  if (trimTrailingZeros) {
    fracPart = fracPart.replace(/0+$/, "");
  }
  if (!fracPart) {
    return `${signPrefix}${symbol}${grouped}`;
  }
  return `${signPrefix}${symbol}${grouped}.${fracPart}`;
}

/**
 * Formats a rupee decimal string (e.g., "1234567.50") using Indian grouping.
 */
export function formatInr(
  rupees: string | null | undefined,
  options: InrFormatOptions = {},
): string {
  if (rupees === null || rupees === undefined || rupees.trim() === "") return NA;
  const parsed = parseDecimalString(rupees);
  if (!parsed) return NA;

  const symbol = options.symbol ?? "Rs ";
  const signed = options.signed ?? false;

  if (options.decimals !== undefined) {
    const scale = Math.max(0, Math.floor(options.decimals));
    const magnitude = roundMagnitudeToScale(parsed, scale);
    return formatScaledUnits(magnitude, scale, parsed.negative, symbol, signed, false);
  }

  // Default: round to paise (2 decimals); omit ".00" for whole rupee amounts
  const paiseMagnitude = roundMagnitudeToScale(parsed, 2);
  const hasPaise = paiseMagnitude % 100n !== 0n;
  return formatScaledUnits(
    hasPaise ? paiseMagnitude : paiseMagnitude / 100n,
    hasPaise ? 2 : 0,
    parsed.negative,
    symbol,
    signed,
    false,
  );
}

function toBigIntPaise(paise: bigint | number): bigint {
  if (typeof paise === "bigint") return paise;
  if (!Number.isSafeInteger(paise)) {
    throw new RangeError(
      `formatPaise requires an integer number of paise (or bigint); received ${String(paise)}`,
    );
  }
  return BigInt(paise);
}

function paiseToDecimalString(paise: bigint): string {
  const negative = paise < 0n;
  const abs = negative ? -paise : paise;
  const rupees = abs / 100n;
  const rem = (abs % 100n).toString().padStart(2, "0");
  return `${negative ? "-" : ""}${rupees.toString()}.${rem}`;
}

/**
 * Formats integer paise (bigint or safe integer number) with Indian grouping.
 * Throws RangeError if a floating-point number is passed.
 */
export function formatPaise(
  paise: bigint | number | null | undefined,
  options: InrFormatOptions = {},
): string {
  if (paise === null || paise === undefined) return NA;
  const value = toBigIntPaise(paise);
  return formatInr(paiseToDecimalString(value), options);
}

function formatCompactFromPaise(signedPaise: bigint, options: CompactInrOptions = {}): string {
  const symbol = options.symbol ?? "Rs ";
  const signed = options.signed ?? false;
  const maxDecimals = Math.max(0, Math.floor(options.maxDecimals ?? 2));

  const negative = signedPaise < 0n;
  const absPaise = negative ? -signedPaise : signedPaise;
  const isZero = absPaise === 0n;
  const signPrefix = isZero ? "" : negative ? "-" : signed ? "+" : "";

  const ONE_LAKH_PAISE = 10_000_000n; // 1,00,000 * 100
  const ONE_CRORE_PAISE = 1_000_000_000n; // 1,00,00,000 * 100

  if (absPaise < ONE_LAKH_PAISE) {
    return formatPaise(signedPaise, { symbol, signed });
  }

  const isCrore = absPaise >= ONE_CRORE_PAISE;
  const unitDivisor = isCrore ? ONE_CRORE_PAISE : ONE_LAKH_PAISE;
  const unitSuffix = isCrore ? " Cr" : " L";

  const scaleFactor = 10n ** BigInt(maxDecimals);
  // Half-up BigInt division: (absPaise * scaleFactor + unitDivisor / 2) / unitDivisor
  const scaled = (absPaise * scaleFactor + unitDivisor / 2n) / unitDivisor;
  const whole = scaled / scaleFactor;
  const frac = maxDecimals > 0 ? (scaled % scaleFactor).toString().padStart(maxDecimals, "0") : "";
  const trimmedFrac = frac.replace(/0+$/, "");

  const formattedNum = trimmedFrac ? `${whole.toString()}.${trimmedFrac}` : whole.toString();
  return `${signPrefix}${symbol}${formattedNum}${unitSuffix}`;
}

/**
 * Compacts rupee decimal strings into Lakh (L) or Crore (Cr) for cards and summaries.
 */
export function formatInrCompact(
  rupees: string | null | undefined,
  options: CompactInrOptions = {},
): string {
  if (rupees === null || rupees === undefined || rupees.trim() === "") return NA;
  const parsed = parseDecimalString(rupees);
  if (!parsed) return NA;
  const absPaise = roundMagnitudeToScale(parsed, 2);
  const signedPaise = parsed.negative && absPaise > 0n ? -absPaise : absPaise;
  return formatCompactFromPaise(signedPaise, options);
}

/**
 * Compacts integer paise into Lakh (L) or Crore (Cr).
 */
export function formatPaiseCompact(
  paise: bigint | number | null | undefined,
  options: CompactInrOptions = {},
): string {
  if (paise === null || paise === undefined) return NA;
  return formatCompactFromPaise(toBigIntPaise(paise), options);
}

/**
 * Formats a percentage value with optional +/- sign and directional arrow.
 */
export function formatPercent(
  value: string | number | null | undefined,
  options: PercentFormatOptions = {},
): string {
  if (value === null || value === undefined || value === "") return NA;
  const raw = typeof value === "number" ? (Number.isFinite(value) ? String(value) : "") : value;
  const parsed = parseDecimalString(raw);
  if (!parsed) return NA;

  const decimals = Math.max(0, Math.floor(options.decimals ?? 2));
  const showSign = options.showSign ?? false;
  const showArrow = options.showArrow ?? false;

  const magnitude = roundMagnitudeToScale(parsed, decimals);
  const isZero = magnitude === 0n;
  const factor = 10n ** BigInt(decimals);
  const intPart = (magnitude / factor).toString();
  const fracPart = decimals > 0 ? (magnitude % factor).toString().padStart(decimals, "0") : "";
  const numText = decimals > 0 ? `${intPart}.${fracPart}` : intPart;

  if (isZero) {
    return `${numText}%`;
  }

  const sign = parsed.negative ? "-" : showSign ? "+" : "";
  const arrow = showArrow ? (parsed.negative ? "▼ " : "▲ ") : "";
  return `${arrow}${sign}${numText}%`;
}

/**
 * Returns formatted text, semantic direction, and screen-reader label for gain/loss deltas.
 * Colour is never the sole indicator of direction.
 */
export function formatSignedDelta(
  value: string | number | null | undefined,
  decimals = 2,
): SignedDelta {
  if (value === null || value === undefined || value === "") {
    return { text: NA, direction: "flat", ariaLabel: "Not available" };
  }
  const raw = typeof value === "number" ? (Number.isFinite(value) ? String(value) : "") : value;
  const parsed = parseDecimalString(raw);
  if (!parsed) {
    return { text: NA, direction: "flat", ariaLabel: "Not available" };
  }

  const safeDecimals = Math.max(0, Math.floor(decimals));
  const magnitude = roundMagnitudeToScale(parsed, safeDecimals);
  const text = formatPercent(raw, { decimals: safeDecimals, showSign: true, showArrow: true });

  const factor = 10n ** BigInt(safeDecimals);
  const absNum =
    safeDecimals > 0
      ? `${(magnitude / factor).toString()}.${(magnitude % factor).toString().padStart(safeDecimals, "0")}`
      : magnitude.toString();

  if (magnitude === 0n) {
    return { text, direction: "flat", ariaLabel: `Unchanged ${absNum} percent` };
  }
  if (parsed.negative) {
    return { text, direction: "down", ariaLabel: `Down ${absNum} percent` };
  }
  return { text, direction: "up", ariaLabel: `Up ${absNum} percent` };
}

function toValidDate(input: Date | string | number): Date | null {
  const date = input instanceof Date ? input : new Date(input);
  return Number.isNaN(date.getTime()) ? null : date;
}

export function formatIstTime(
  input: Date | string | number,
  options: { includeSeconds?: boolean } = {},
): string {
  const date = toValidDate(input);
  if (!date) return NA;
  const formatted = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    second: options.includeSeconds ? "2-digit" : undefined,
    hourCycle: "h23",
  }).format(date);
  return `${formatted} IST`;
}

export function formatIstDate(input: Date | string | number): string {
  const date = toValidDate(input);
  if (!date) return NA;
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(date);
}

export function formatIstDateTime(input: Date | string | number): string {
  const date = toValidDate(input);
  if (!date) return NA;
  return `${formatIstDate(date)}, ${formatIstTime(date)}`;
}

function parseHhMm(hhmm: string): number {
  const [h, m] = hhmm.split(":").map(Number);
  return h * 60 + m;
}

/**
 * Computes market status for a given instant using configurable schedule boundaries.
 */
export function getMarketStatus(
  now: Date,
  schedule: MarketScheduleConfig = DEFAULT_MARKET_SCHEDULE,
): MarketStatus {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: schedule.timezone,
    weekday: "short",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).formatToParts(now);

  const pick = (type: Intl.DateTimeFormatPartTypes) =>
    parts.find((part) => part.type === type)?.value ?? "";

  const weekday = pick("weekday");
  if (weekday === "Sat" || weekday === "Sun") {
    return "closed";
  }

  const minutes = Number(pick("hour")) * 60 + Number(pick("minute"));
  const open = parseHhMm(schedule.open);
  const decisionStart = parseHhMm(schedule.decisionWindowStart);
  const orderCutoff = parseHhMm(schedule.orderCutoff);
  const close = parseHhMm(schedule.close);

  if (minutes < open || minutes >= close) return "closed";
  if (minutes >= orderCutoff) return "post_cutoff";
  if (minutes >= decisionStart) return "decision_window";
  return "open";
}
