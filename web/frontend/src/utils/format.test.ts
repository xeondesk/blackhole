import { describe, expect, it } from "vitest";

import {
  formatBytes,
  formatNumber,
  safeExternalUrl,
  splitDomains,
} from "./format";

describe("formatBytes", () => {
  it("formats byte ranges with appropriate units", () => {
    expect(formatBytes(0)).toBe("0 B");
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2048)).toBe("2.00 KB");
    expect(formatBytes(15360)).toBe("15.0 KB");
    expect(formatBytes(150 * 1024)).toBe("150 KB");
    expect(formatBytes(3.5 * 1024 * 1024)).toBe("3.50 MB");
    expect(formatBytes(2.4 * 1024 * 1024 * 1024)).toBe("2.40 GB");
  });

  it("handles invalid values", () => {
    expect(formatBytes(Number.NaN)).toBe("0 B");
    expect(formatBytes(-5)).toBe("0 B");
  });
});

describe("formatNumber", () => {
  it("groups large numbers with commas", () => {
    expect(formatNumber(1234567)).toBe("1,234,567");
    expect(formatNumber(0)).toBe("0");
  });
});

describe("safeExternalUrl", () => {
  it("accepts http and https URLs", () => {
    expect(safeExternalUrl("https://example.com")).toBe(
      "https://example.com/",
    );
    expect(safeExternalUrl("http://example.com/path")).toBe(
      "http://example.com/path",
    );
  });

  it("rejects other schemes and malformed input", () => {
    expect(safeExternalUrl("javascript:alert(1)")).toBeNull();
    expect(safeExternalUrl("ftp://example.com")).toBeNull();
    expect(safeExternalUrl("")).toBeNull();
    expect(safeExternalUrl("not a url")).toBeNull();
  });
});

describe("splitDomains", () => {
  it("splits on whitespace, commas, and duplicate entries", () => {
    expect(splitDomains("a.com\nb.com")).toEqual(["a.com", "b.com"]);
    expect(splitDomains("a.com, b.com c.com")).toEqual([
      "a.com",
      "b.com",
      "c.com",
    ]);
    expect(splitDomains("  ")).toEqual([]);
  });
});
