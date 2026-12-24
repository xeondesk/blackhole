"""Shared filesystem helpers for web services."""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Optional


def iso_from_timestamp(timestamp: float) -> str:
    return (
        datetime.fromtimestamp(timestamp, tz=timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
    )


def iso_now() -> str:
    return iso_from_timestamp(datetime.now(tz=timezone.utc).timestamp())


def latest_mtime(paths: Iterable[Path]) -> Optional[str]:
    timestamps = []
    for path in paths:
        try:
            if path.is_file():
                timestamps.append(path.stat().st_mtime)
        except OSError:
            continue
    if not timestamps:
        return None
    return iso_from_timestamp(max(timestamps))


def load_json_object(path: Path) -> Optional[dict]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def as_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")
    return bool(value)
