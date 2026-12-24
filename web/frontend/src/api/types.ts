export type SourceKind = "base" | "extension";

export interface HealthResponse {
  status: string;
  version: string;
  repo_ready: boolean;
}

export interface SourceMetadata {
  id: string;
  kind: SourceKind;
  extension: string | null;
  name: string;
  description: string;
  homeurl: string;
  frequency: string;
  issues: string;
  url: string;
  license: string;
  paused: boolean;
  last_updated: string | null;
}

export interface ExtensionInfo {
  id: string;
  name: string;
  description: string;
  source_ids: string[];
  last_updated: string | null;
}

export interface SourcesResponse {
  sources: SourceMetadata[];
  extensions: ExtensionInfo[];
}

export interface VariantSourceMetadata {
  name: string;
  description: string;
  homeurl: string;
  frequency: string;
  issues: string;
  url: string;
  license: string;
  paused: boolean;
}

export interface Variant {
  id: string;
  extensions: string[];
  no_unified_blackhole: boolean;
  entries: number;
  size_bytes: number;
  location: string;
  updated_at: string | null;
  sources: VariantSourceMetadata[];
  has_readme: boolean;
  download_url: string;
  readme_url: string;
}

export interface VariantsResponse {
  variants: Variant[];
  total: number;
}

export interface VariantStat {
  id: string;
  entries: number;
  extensions: string[];
  no_unified_blackhole: boolean;
  location: string;
  size_bytes: number;
  updated_at: string | null;
}

export interface StatsSummary {
  variants: number;
  extensions: number;
  base_sources: number;
  extension_sources: number;
  base_entries: number;
  largest_variant_id: string | null;
  largest_variant_entries: number;
  generated_at: string;
}

export interface HistoryPoint {
  date: string;
  entries: number;
}

export interface StatsResponse {
  summary: StatsSummary;
  variants: VariantStat[];
  history: HistoryPoint[];
}

export interface GenerateRequest {
  target_ip: string;
  extensions: string[];
  skip_static_blackhole: boolean;
  compress: boolean;
  minimise: boolean;
  nounifiedblackhole: boolean;
  keepdomaincomments: boolean;
}

export interface GenerateResponse {
  filename: string;
  content_type: string;
  rule_count: number;
  size_bytes: number;
  warnings: string[];
  download_url: string;
  preview: string;
  preview_truncated: boolean;
  extensions: string[];
  expires_in_seconds: number;
}

export interface CheckRequest {
  domains: string[];
  extensions: string[];
}

export interface CheckMatch {
  source_id: string;
  name: string;
  kind: SourceKind;
  extension: string | null;
}

export interface CheckResult {
  query: string;
  domain: string;
  valid: boolean;
  error: string | null;
  blocked: boolean;
  blocked_by: string[];
  matches: CheckMatch[];
}

export interface CheckResponse {
  results: CheckResult[];
  selected_extensions: string[];
  variant: string;
  total_checked: number;
  total_blocked: number;
}
