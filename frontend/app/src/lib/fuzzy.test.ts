import { describe, expect, it } from "vitest";
import { fuzzyMatch } from "./fuzzy";

describe("fuzzyMatch", () => {
  it("matches substrings and one-character typos", () => {
    expect(fuzzyMatch("NIFTYBEES Nippon India ETF", "niftybees")).toBe(true);
    expect(fuzzyMatch("NIFTYBEES", "NIFTYBEE")).toBe(true);
    expect(fuzzyMatch("NIFTYBEES", "NIFTYBEESS")).toBe(true);
    expect(fuzzyMatch("NIFTYBEES", "NIFTYBESE")).toBe(true);
    expect(fuzzyMatch("Screener", "Screner")).toBe(true);
  });

  it("rejects distant queries", () => {
    expect(fuzzyMatch("NIFTYBEES", "GOLD")).toBe(false);
  });
});
