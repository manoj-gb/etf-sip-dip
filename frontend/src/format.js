const inr = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 2 });

export function money(value) {
  if (value === null || value === undefined || value === "") return "n/a";
  const number = Number(value);
  if (!Number.isFinite(number)) return "n/a";
  if (Math.abs(number) >= 1e7) return "Rs " + (number / 1e7).toFixed(2) + " Cr";
  if (Math.abs(number) >= 1e5) return "Rs " + (number / 1e5).toFixed(2) + " L";
  return "Rs " + inr.format(number);
}

export function pct(value) {
  if (value === null || value === undefined || value === "") return "n/a";
  const number = Number(value);
  if (!Number.isFinite(number)) return "n/a";
  const sign = number > 0 ? "+" : "";
  return sign + number.toFixed(2) + "%";
}

export function plain(value) {
  if (value === null || value === undefined || value === "") return "n/a";
  const number = Number(value);
  if (!Number.isFinite(number)) return "n/a";
  return number.toFixed(2);
}

export function metricCell(metric, unit) {
  if (!metric || metric.value === null || metric.value === undefined) {
    return { text: "n/a", title: metric && metric.reason ? metric.reason : "missing" };
  }
  if (unit === "inr") return { text: money(metric.value), title: metric.as_of || "" };
  if (unit === "pct") return { text: pct(metric.value), title: metric.as_of || "" };
  return { text: plain(metric.value), title: metric.as_of || "" };
}

export function signedClass(value) {
  const number = Number(value);
  if (!Number.isFinite(number) || number === 0) return "";
  return number > 0 ? "up" : "down";
}

export function istNow() {
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  }).format(new Date());
}

export function marketStatus() {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
    weekday: "short",
  }).formatToParts(new Date());
  const pick = (type) => parts.find((part) => part.type === type).value;
  const weekday = pick("weekday");
  const minutes = Number(pick("hour")) * 60 + Number(pick("minute"));
  if (weekday === "Sat" || weekday === "Sun") return "Closed";
  if (minutes >= 15 * 60 + 30) return "Closed";
  if (minutes >= 14 * 60 + 45) return "Pre-close window";
  if (minutes >= 9 * 60 + 15) return "Open";
  return "Closed";
}
