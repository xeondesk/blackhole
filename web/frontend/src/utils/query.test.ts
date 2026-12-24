import { describe, expect, it } from "vitest";

import {
  DEFAULT_TARGET_IP,
  buildCheckParams,
  buildGenerateParams,
  parseCheckParams,
  parseGenerateParams,
  toGenerateRequest,
} from "./query";

describe("generate query state", () => {
  it("round-trips options through URL params", () => {
    const form = {
      targetIp: "127.0.0.1",
      extensions: ["social", "gambling"],
      skipStaticBlackhole: true,
      compress: false,
      minimise: true,
      nounifiedblackhole: false,
      keepDomainComments: false,
    };
    const params = buildGenerateParams(form);
    expect(params.get("ip")).toBe("127.0.0.1");
    expect(params.get("ext")).toBe("gambling,social");
    expect(params.get("skip_static")).toBe("1");
    expect(params.get("minimise")).toBe("1");
    expect(params.get("comments")).toBe("0");
    expect(params.get("compress")).toBeNull();

    const parsed = parseGenerateParams(params);
    expect(parsed).toEqual(form);
  });

  it("defaults the target IP when absent", () => {
    const parsed = parseGenerateParams(new URLSearchParams());
    expect(parsed.targetIp).toBe(DEFAULT_TARGET_IP);
    expect(parsed.extensions).toEqual([]);
    expect(parsed.keepDomainComments).toBe(true);
  });

  it("deduplicates and sorts extension params", () => {
    const parsed = parseGenerateParams(
      new URLSearchParams("ext=social,social,gambling"),
    );
    expect(parsed.extensions).toEqual(["gambling", "social"]);
  });

  it("disables minimise when compress is present", () => {
    const parsed = parseGenerateParams(
      new URLSearchParams("compress=1&minimise=1"),
    );
    expect(parsed.compress).toBe(true);
    expect(parsed.minimise).toBe(false);
  });
});

describe("check query state", () => {
  it("round-trips domains and extensions", () => {
    const form = {
      domainsText: "a.example.com\nb.example.com",
      extensions: ["social"],
    };
    const params = buildCheckParams(form);
    expect(params.get("domains")).toBe("a.example.com,b.example.com");
    expect(params.get("ext")).toBe("social");

    const parsed = parseCheckParams(params);
    expect(parsed.domainsText.split("\n").sort()).toEqual([
      "a.example.com",
      "b.example.com",
    ]);
    expect(parsed.extensions).toEqual(["social"]);
  });
});

describe("toGenerateRequest", () => {
  it("maps form state to the API request shape", () => {
    const request = toGenerateRequest({
      targetIp: " 0.0.0.0 ",
      extensions: ["social", "social"],
      skipStaticBlackhole: false,
      compress: true,
      minimise: false,
      nounifiedblackhole: true,
      keepDomainComments: true,
    });
    expect(request).toEqual({
      target_ip: "0.0.0.0",
      extensions: ["social"],
      skip_static_blackhole: false,
      compress: true,
      minimise: false,
      nounifiedblackhole: true,
      keepdomaincomments: true,
    });
  });
});
