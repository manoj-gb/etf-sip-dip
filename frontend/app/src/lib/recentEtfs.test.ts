import { beforeEach, describe, expect, it } from "vitest";
import { readRecentEtfs, rememberRecentEtf } from "./recentEtfs";

describe("recent ETFs", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it("stores newest first and respects the limit", () => {
    rememberRecentEtf({ symbol: "niftybees", name: "Nifty BeES" }, 2);
    rememberRecentEtf({ symbol: "goldbees" }, 2);
    rememberRecentEtf({ symbol: "juniorbees" }, 2);
    expect(readRecentEtfs().map((item) => item.symbol)).toEqual(["JUNIORBEES", "GOLDBEES"]);
  });
});
