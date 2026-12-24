import type {
  ExtensionInfo,
  GenerateResponse,
  SourceMetadata,
  Variant,
} from "../api/types";

export function makeExtension(overrides: Partial<ExtensionInfo> = {}): ExtensionInfo {
  return {
    id: "social",
    name: "Social Extension",
    description: "Social media blocking sources",
    source_ids: ["extensions/social"],
    last_updated: "2026-01-01T00:00:00Z",
    ...overrides,
  };
}

export function makeSource(
  overrides: Partial<SourceMetadata> = {},
): SourceMetadata {
  return {
    id: "data/one",
    kind: "base",
    extension: null,
    name: "Source One",
    description: "First test source",
    homeurl: "https://one.example",
    frequency: "frequently",
    issues: "https://one.example/issues",
    url: "https://one.example/hosts",
    license: "MIT",
    paused: false,
    last_updated: "2026-01-01T00:00:00Z",
    ...overrides,
  };
}

export function makeVariant(overrides: Partial<Variant> = {}): Variant {
  return {
    id: "base",
    extensions: [],
    no_unified_blackhole: false,
    entries: 123456,
    size_bytes: 4567890,
    location: "",
    updated_at: "2026-01-01T00:00:00Z",
    sources: [],
    has_readme: true,
    download_url: "/api/variants/base/blackhole",
    readme_url: "/api/variants/base/readme",
    ...overrides,
  };
}

export function makeGenerateResponse(
  overrides: Partial<GenerateResponse> = {},
): GenerateResponse {
  return {
    filename: "blackhole",
    content_type: "text/plain; charset=utf-8",
    rule_count: 42,
    size_bytes: 1234,
    warnings: [],
    download_url: "/api/generate/token123/download",
    preview: "# Title: khulnasoft/blackhole\n0.0.0.0 ads.example.com\n",
    preview_truncated: false,
    extensions: [],
    expires_in_seconds: 600,
    ...overrides,
  };
}
