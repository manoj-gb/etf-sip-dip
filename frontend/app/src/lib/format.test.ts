import { describe, expect, it } from "vitest";
import {
  formatIndianGrouping,
  formatInr,
  formatInrCompact,
  formatIstDate,
  formatIstDateTime,
  formatIstTime,
  formatPaise,
  formatPaiseCompact,
  formatPercent,
  formatSignedDelta,
  getMarketStatus,
  type MarketScheduleConfig,
} from "./format";

describe("formatIndianGrouping", () => {
  it("groups digits according to the Indian numbering system", () => {
    expect(formatIndianGrouping("0")).toBe("0");
    expect(formatIndianGrouping("999")).toBe("999");
    expect(formatIndianGrouping("1000")).toBe("1,000");
    expect(formatIndianGrouping("12345")).toBe("12,345");
    expect(formatIndianGrouping("123456")).toBe("1,23,456");
    expect(formatIndianGrouping("1234567")).toBe("12,34,567");
    expect(formatIndianGrouping("10000000")).toBe("1,00,00,000");
    expect(formatIndianGrouping("12345678901234567890")).toBe("1,23,45,67,89,01,23,45,67,890");
  });
});

describe("formatInr", () => {
  it("formats rupee decimal strings using exact string/BigInt math without float loss", () => {
    expect(formatInr("1234567")).toBe("Rs 12,34,567");
    expect(formatInr("1234567.5")).toBe("Rs 12,34,567.50");
    expect(formatInr("1234567.89")).toBe("Rs 12,34,567.89");
    expect(formatInr("1234567.895", { decimals: 2 })).toBe("Rs 12,34,567.90");
    expect(formatInr("99999999999999999.99", { decimals: 2 })).toBe(
      "Rs 99,99,99,99,99,99,99,999.99",
    );
  });

  it("handles negatives, zero, signed option, and empty inputs cleanly", () => {
    expect(formatInr("-45000.25")).toBe("-Rs 45,000.25");
    expect(formatInr("0")).toBe("Rs 0");
    expect(formatInr("-0.00", { decimals: 2 })).toBe("Rs 0.00");
    expect(formatInr("1500", { signed: true })).toBe("+Rs 1,500");
    expect(formatInr("-1500", { signed: true })).toBe("-Rs 1,500");
    expect(formatInr("0", { signed: true })).toBe("Rs 0");
    expect(formatInr(null)).toBe("n/a");
    expect(formatInr(undefined)).toBe("n/a");
    expect(formatInr("")).toBe("n/a");
    expect(formatInr("not-a-number")).toBe("n/a");
  });
});

describe("formatPaise", () => {
  it("formats bigint and safe integer paise accurately", () => {
    expect(formatPaise(0n)).toBe("Rs 0");
    expect(formatPaise(100n)).toBe("Rs 1");
    expect(formatPaise(123456789n)).toBe("Rs 12,34,567.89");
    expect(formatPaise(-32000050n)).toBe("-Rs 3,20,000.50");
    expect(formatPaise(150050)).toBe("Rs 1,500.50");
    expect(formatPaise(150000, { decimals: 2 })).toBe("Rs 1,500.00");
    expect(formatPaise(null)).toBe("n/a");
  });

  it("rejects non-integer floating-point numbers to enforce the no-float money rule", () => {
    expect(() => formatPaise(12.34)).toThrow(RangeError);
  });
});

describe("formatInrCompact and formatPaiseCompact", () => {
  it("compacts lakhs and crores per design.md examples", () => {
    expect(formatInrCompact("320000")).toBe("Rs 3.2 L");
    expect(formatInrCompact("325000")).toBe("Rs 3.25 L");
    expect(formatInrCompact("14000000")).toBe("Rs 1.4 Cr");
    expect(formatInrCompact("-320000")).toBe("-Rs 3.2 L");
    expect(formatInrCompact("300000")).toBe("Rs 3 L");
    expect(formatInrCompact("99999")).toBe("Rs 99,999");
    expect(formatInrCompact("99999.995")).toBe("Rs 1 L");
    expect(formatInrCompact("0")).toBe("Rs 0");
    expect(formatInrCompact(null)).toBe("n/a");

    expect(formatPaiseCompact(32000000n)).toBe("Rs 3.2 L");
    expect(formatPaiseCompact(1400000000n)).toBe("Rs 1.4 Cr");
    expect(formatPaiseCompact(-1450000000n)).toBe("-Rs 1.45 Cr");
  });
});

describe("formatPercent and formatSignedDelta", () => {
  it("includes sign and arrow alongside colour direction so colour is never the sole signal", () => {
    expect(formatPercent("1.25", { showSign: true, showArrow: true })).toBe("▲ +1.25%");
    expect(formatPercent("-0.3", { showSign: true, showArrow: true })).toBe("▼ -0.30%");
    expect(formatPercent("0", { showSign: true, showArrow: true })).toBe("0.00%");
    expect(formatPercent("-0.001", { decimals: 2, showSign: true, showArrow: true })).toBe("0.00%");
    expect(formatPercent(null)).toBe("n/a");

    expect(formatSignedDelta("2.5")).toEqual({
      text: "▲ +2.50%",
      direction: "up",
      ariaLabel: "Up 2.50 percent",
    });
    expect(formatSignedDelta("-1.05")).toEqual({
      text: "▼ -1.05%",
      direction: "down",
      ariaLabel: "Down 1.05 percent",
    });
    expect(formatSignedDelta("0")).toEqual({
      text: "0.00%",
      direction: "flat",
      ariaLabel: "Unchanged 0.00 percent",
    });
  });
});

describe("IST timestamp formatting and market status", () => {
  it("formats UTC instants in Asia/Kolkata regardless of host timezone", () => {
    // 2026-11-12T09:30:00Z === 15:00 IST on 12 Nov 2026
    const utc = "2026-11-12T09:30:00Z";
    expect(formatIstTime(utc)).toBe("15:00 IST");
    expect(formatIstTime(utc, { includeSeconds: true })).toBe("15:00:00 IST");
    expect(formatIstDate(utc)).toBe("12 Nov 2026");
    expect(formatIstDateTime(utc)).toBe("12 Nov 2026, 15:00 IST");

    // Crosses midnight into next IST calendar day: 19:00 UTC === 00:30 IST next day
    const crossMidnight = "2026-11-12T19:00:00Z";
    expect(formatIstDate(crossMidnight)).toBe("13 Nov 2026");
    expect(formatIstTime(crossMidnight)).toBe("00:30 IST");

    expect(formatIstTime("not-a-date")).toBe("n/a");
  });

  it("derives market status from configurable schedule boundaries", () => {
    const schedule: MarketScheduleConfig = {
      timezone: "Asia/Kolkata",
      open: "09:15",
      decisionWindowStart: "15:00",
      orderCutoff: "15:20",
      close: "15:30",
    };

    // Thursday 12 Nov 2026
    expect(getMarketStatus(new Date("2026-11-12T03:44:00Z"), schedule)).toBe("closed"); // 09:14 IST
    expect(getMarketStatus(new Date("2026-11-12T03:45:00Z"), schedule)).toBe("open"); // 09:15 IST
    expect(getMarketStatus(new Date("2026-11-12T09:29:00Z"), schedule)).toBe("open"); // 14:59 IST
    expect(getMarketStatus(new Date("2026-11-12T09:30:00Z"), schedule)).toBe("decision_window"); // 15:00 IST
    expect(getMarketStatus(new Date("2026-11-12T09:49:00Z"), schedule)).toBe("decision_window"); // 15:19 IST
    expect(getMarketStatus(new Date("2026-11-12T09:50:00Z"), schedule)).toBe("post_cutoff"); // 15:20 IST
    expect(getMarketStatus(new Date("2026-11-12T10:00:00Z"), schedule)).toBe("closed"); // 15:30 IST

    // Saturday 14 Nov 2026 at 11:00 IST
    expect(getMarketStatus(new Date("2026-11-14T05:30:00Z"), schedule)).toBe("closed");
  });
});
