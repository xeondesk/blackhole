import type { GenerateRequest } from "../api/types";

export interface GenerateFormState {
  targetIp: string;
  extensions: string[];
  skipStaticBlackhole: boolean;
  compress: boolean;
  minimise: boolean;
  nounifiedblackhole: boolean;
  keepDomainComments: boolean;
}

export const DEFAULT_TARGET_IP = "0.0.0.0";

function splitList(value: string | null): string[] {
  if (!value) {
    return [];
  }
  return Array.from(
    new Set(
      value
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean),
    ),
  ).sort();
}

function isTruthyFlag(value: string | null): boolean {
  return value === "1" || value === "true";
}

export function parseGenerateParams(params: URLSearchParams): GenerateFormState {
  const compress = isTruthyFlag(params.get("compress"));
  const minimise = isTruthyFlag(params.get("minimise")) && !compress;
  return {
    targetIp: params.get("ip")?.trim() || DEFAULT_TARGET_IP,
    extensions: splitList(params.get("ext")),
    skipStaticBlackhole: isTruthyFlag(params.get("skip_static")),
    compress,
    minimise,
    nounifiedblackhole: isTruthyFlag(params.get("nounified")),
    keepDomainComments: params.get("comments") !== "0",
  };
}

export function buildGenerateParams(form: GenerateFormState): URLSearchParams {
  const params = new URLSearchParams();
  const ip = form.targetIp.trim();
  if (ip && ip !== DEFAULT_TARGET_IP) {
    params.set("ip", ip);
  }
  if (form.extensions.length > 0) {
    params.set("ext", [...form.extensions].sort().join(","));
  }
  if (form.skipStaticBlackhole) {
    params.set("skip_static", "1");
  }
  if (form.compress) {
    params.set("compress", "1");
  }
  if (form.minimise) {
    params.set("minimise", "1");
  }
  if (form.nounifiedblackhole) {
    params.set("nounified", "1");
  }
  if (!form.keepDomainComments) {
    params.set("comments", "0");
  }
  return params;
}

export function toGenerateRequest(form: GenerateFormState): GenerateRequest {
  return {
    target_ip: form.targetIp.trim(),
    extensions: Array.from(new Set([...form.extensions].sort())),
    skip_static_blackhole: form.skipStaticBlackhole,
    compress: form.compress,
    minimise: form.minimise,
    nounifiedblackhole: form.nounifiedblackhole,
    keepdomaincomments: form.keepDomainComments,
  };
}

export interface CheckFormState {
  domainsText: string;
  extensions: string[];
}

export function parseCheckParams(params: URLSearchParams): CheckFormState {
  return {
    domainsText: splitList(params.get("domains")).join("\n"),
    extensions: splitList(params.get("ext")),
  };
}

export function buildCheckParams(form: CheckFormState): URLSearchParams {
  const params = new URLSearchParams();
  const domains = form.domainsText
    .split(/[\s,]+/)
    .map((item) => item.trim())
    .filter(Boolean);
  if (domains.length > 0) {
    params.set("domains", domains.join(","));
  }
  if (form.extensions.length > 0) {
    params.set("ext", [...form.extensions].sort().join(","));
  }
  return params;
}
