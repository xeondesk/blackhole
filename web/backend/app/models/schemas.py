"""Pydantic request and response schemas for the web API."""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

import ipaddress
import re


def _normalize_extension_names(values: List[str]) -> List[str]:
    cleaned: List[str] = []
    for value in values:
        if not isinstance(value, str):
            raise ValueError("extensions must be strings")
        value = value.strip()
        if (
            not value
            or len(value) > 64
            or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value)
        ):
            raise ValueError("invalid extension name")
        if value not in cleaned:
            cleaned.append(value)
    return cleaned


class HealthResponse(BaseModel):
    status: str
    version: str
    repo_ready: bool


class SourceMetadata(BaseModel):
    id: str
    kind: Literal["base", "extension"]
    extension: Optional[str] = None
    name: str
    description: str = ""
    homeurl: str = ""
    frequency: str = ""
    issues: str = ""
    url: str = ""
    license: str = ""
    paused: bool = False
    last_updated: Optional[str] = None


class ExtensionInfo(BaseModel):
    id: str
    name: str
    description: str = ""
    source_ids: List[str] = Field(default_factory=list)
    last_updated: Optional[str] = None


class SourcesResponse(BaseModel):
    sources: List[SourceMetadata]
    extensions: List[ExtensionInfo]


class VariantSourceMetadata(BaseModel):
    name: str = ""
    description: str = ""
    homeurl: str = ""
    frequency: str = ""
    issues: str = ""
    url: str = ""
    license: str = ""
    paused: bool = False


class Variant(BaseModel):
    id: str
    extensions: List[str]
    no_unified_blackhole: bool
    entries: int
    size_bytes: int
    location: str
    updated_at: Optional[str] = None
    sources: List[VariantSourceMetadata] = Field(default_factory=list)
    has_readme: bool = False
    download_url: str
    readme_url: str


class VariantsResponse(BaseModel):
    variants: List[Variant]
    total: int


class VariantStat(BaseModel):
    id: str
    entries: int
    extensions: List[str]
    no_unified_blackhole: bool
    location: str
    size_bytes: int
    updated_at: Optional[str] = None


class StatsSummary(BaseModel):
    variants: int
    extensions: int
    base_sources: int
    extension_sources: int
    base_entries: int
    largest_variant_id: Optional[str] = None
    largest_variant_entries: int = 0
    generated_at: str


class HistoryPoint(BaseModel):
    date: str
    entries: int


class StatsResponse(BaseModel):
    summary: StatsSummary
    variants: List[VariantStat]
    history: List[HistoryPoint]


class GenerateRequest(BaseModel):
    target_ip: str = "0.0.0.0"
    extensions: List[str] = Field(default_factory=list, max_length=32)
    skip_static_blackhole: bool = False
    compress: bool = False
    minimise: bool = False
    nounifiedblackhole: bool = False
    keepdomaincomments: bool = True

    @field_validator("target_ip")
    @classmethod
    def validate_target_ip(cls, value: str) -> str:
        value = value.strip()
        try:
            return str(ipaddress.ip_address(value))
        except ValueError:
            raise ValueError(
                "target_ip must be a valid IPv4 or IPv6 address"
            ) from None

    @field_validator("extensions")
    @classmethod
    def validate_extensions(cls, values: List[str]) -> List[str]:
        return _normalize_extension_names(values)


class GenerateResponse(BaseModel):
    filename: str
    content_type: str
    rule_count: int
    size_bytes: int
    warnings: List[str]
    download_url: str
    preview: str
    preview_truncated: bool
    extensions: List[str]
    expires_in_seconds: int


class CheckRequest(BaseModel):
    domains: List[str] = Field(..., min_length=1, max_length=1000)
    extensions: List[str] = Field(default_factory=list, max_length=32)

    @field_validator("domains")
    @classmethod
    def validate_domain_lengths(cls, values: List[str]) -> List[str]:
        for value in values:
            if not isinstance(value, str):
                raise ValueError("domains must be strings")
            if len(value) > 512:
                raise ValueError("each domain must be at most 512 characters")
        return values

    @field_validator("extensions")
    @classmethod
    def validate_check_extensions(cls, values: List[str]) -> List[str]:
        return _normalize_extension_names(values)


class CheckMatch(BaseModel):
    source_id: str
    name: str
    kind: Literal["base", "extension"]
    extension: Optional[str] = None


class CheckResult(BaseModel):
    query: str
    domain: str
    valid: bool
    error: Optional[str] = None
    blocked: bool
    blocked_by: List[str]
    matches: List[CheckMatch]


class CheckResponse(BaseModel):
    results: List[CheckResult]
    selected_extensions: List[str]
    variant: str
    total_checked: int
    total_blocked: int
