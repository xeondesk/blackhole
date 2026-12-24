"""Runtime settings for the blackhole web backend."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


def _default_repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _int_env(name: str, default: int) -> int:
    value = os.environ.get(name)
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        return default


def _list_env(name: str) -> List[str]:
    value = os.environ.get(name, "")
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class WebSettings:
    """Settings shared by the API, services, middleware, and tests."""

    repo_root: Path
    frontend_dist: Path
    cors_origins: List[str] = field(default_factory=list)
    max_body_bytes: int = 64 * 1024
    max_domains_per_check: int = 500
    max_generated_bytes: int = 32 * 1024 * 1024
    preview_chars: int = 4000
    download_ttl_seconds: int = 600
    download_max_entries: int = 16
    download_max_bytes: int = 64 * 1024 * 1024
    generation_cache_entries: int = 8
    generate_concurrency: int = 2
    generate_timeout_seconds: float = 30.0
    check_concurrency: int = 4
    check_timeout_seconds: float = 15.0
    rate_limit_requests: int = 120
    rate_limit_window_seconds: int = 60
    app_version: str = "0.1.0"


def load_settings(
    repo_root: Optional[Path] = None,
    frontend_dist: Optional[Path] = None,
    **overrides,
) -> WebSettings:
    """Build settings from environment variables and explicit overrides."""

    root = Path(
        repo_root
        or os.environ.get("BLACKHOLE_REPO_ROOT")
        or str(_default_repo_root())
    ).resolve()
    dist = Path(
        frontend_dist
        or os.environ.get("BLACKHOLE_FRONTEND_DIST")
        or str(root / "web" / "frontend" / "dist")
    ).resolve()

    values = {
        "cors_origins": _list_env("BLACKHOLE_CORS_ORIGINS"),
        "max_body_bytes": _int_env("BLACKHOLE_MAX_BODY_BYTES", 64 * 1024),
        "max_domains_per_check": _int_env("BLACKHOLE_MAX_CHECK_DOMAINS", 500),
        "max_generated_bytes": _int_env(
            "BLACKHOLE_MAX_GENERATED_BYTES", 32 * 1024 * 1024
        ),
        "preview_chars": _int_env("BLACKHOLE_PREVIEW_CHARS", 4000),
        "download_ttl_seconds": _int_env("BLACKHOLE_DOWNLOAD_TTL", 600),
        "download_max_entries": _int_env("BLACKHOLE_DOWNLOAD_MAX_ENTRIES", 16),
        "download_max_bytes": _int_env(
            "BLACKHOLE_DOWNLOAD_MAX_BYTES", 64 * 1024 * 1024
        ),
        "generation_cache_entries": _int_env("BLACKHOLE_GENERATION_CACHE", 8),
        "generate_concurrency": _int_env("BLACKHOLE_GENERATE_CONCURRENCY", 2),
        "generate_timeout_seconds": float(
            _int_env("BLACKHOLE_GENERATE_TIMEOUT", 30)
        ),
        "check_concurrency": _int_env("BLACKHOLE_CHECK_CONCURRENCY", 4),
        "check_timeout_seconds": float(_int_env("BLACKHOLE_CHECK_TIMEOUT", 15)),
        "rate_limit_requests": _int_env("BLACKHOLE_RATE_LIMIT", 120),
        "rate_limit_window_seconds": _int_env(
            "BLACKHOLE_RATE_LIMIT_WINDOW", 60
        ),
    }
    values.update(overrides)
    return WebSettings(repo_root=root, frontend_dist=dist, **values)
