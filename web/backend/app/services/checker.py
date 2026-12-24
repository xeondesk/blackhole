"""Domain normalization and indexed blackhole checking."""

import os
import re
import threading
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import urlsplit

from app.models.schemas import (
    CheckMatch,
    CheckRequest,
    CheckResponse,
    CheckResult,
)
from app.services.catalog import CatalogService
from app.services.common import as_text, load_json_object
from app.services.errors import OptionValidationError, ServiceBusyError
from app.settings import WebSettings

_IPV4_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")
_LABEL_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")
_STATIC_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "local",
    "broadcasthost",
    "ip6-localhost",
    "ip6-loopback",
    "ip6-localnet",
    "ip6-mcastprefix",
    "ip6-allnodes",
    "ip6-allrouters",
    "ip6-allblackhole",
}

SourceRef = Dict[str, str]


def normalize_hostname(value: str) -> Optional[str]:
    """Normalize and validate a hostname for index/query comparison."""

    candidate = value.strip().strip(".").lower()
    if not candidate or len(candidate) > 253:
        return None
    try:
        candidate = candidate.encode("idna").decode("ascii").lower()
    except UnicodeError:
        return None
    if candidate in _STATIC_HOSTNAMES:
        return None
    labels = candidate.split(".")
    if len(labels) < 2:
        return None
    if not all(_LABEL_RE.fullmatch(label) for label in labels):
        return None
    if not any(character.isalpha() for character in labels[-1]):
        return None
    return candidate


def normalize_query_domain(raw: str) -> Tuple[Optional[str], Optional[str]]:
    """Return ``(normalized_domain, error)`` for a user supplied value."""

    if not isinstance(raw, str):
        return None, "Domain must be a string"
    value = raw.strip()
    if not value:
        return None, "Domain is empty"
    if len(value) > 512:
        return None, "Domain is too long"
    if any(character.isspace() for character in value):
        return None, "Invalid domain"

    if "://" in value:
        parsed = urlsplit(value)
        host = parsed.hostname
        if not host:
            return None, "Invalid domain"
        value = host
    else:
        value = value.split("/", 1)[0]
        if "@" in value:
            return None, "Invalid domain"
        if value.count(":") == 1:
            host, port = value.rsplit(":", 1)
            if port.isdigit():
                value = host
            else:
                return None, "Invalid domain"
        elif ":" in value:
            return None, "Invalid domain"

    normalized = normalize_hostname(value)
    if normalized is None:
        return None, "Invalid domain"
    return normalized, None


def domain_from_rule_line(line: str) -> Optional[str]:
    """Extract a normalized domain from a single hosts-file line."""

    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return None
    stripped = stripped.split("#", 1)[0].strip()
    if not stripped or "::1" in stripped or "@" in stripped:
        return None
    tokens = stripped.replace("\t", " ").split()
    if not tokens:
        return None
    if _IPV4_RE.fullmatch(tokens[0]):
        if len(tokens) < 2:
            return None
        candidate = tokens[1]
    else:
        candidate = tokens[0]
    return normalize_hostname(candidate)


class CheckerService:
    """Build and cache domain-to-source indexes from local blackhole files."""

    def __init__(
        self,
        repo_root: Path,
        catalog: CatalogService,
        settings: WebSettings,
    ):
        self.repo_root = Path(repo_root)
        self.catalog = catalog
        self.settings = settings
        self._lock = threading.Lock()
        self._fingerprint: Optional[Tuple] = None
        self._base_index: Dict[str, List[SourceRef]] = {}
        self._extension_indexes: Dict[str, Dict[str, List[SourceRef]]] = {}
        self._semaphore = threading.BoundedSemaphore(
            max(1, settings.check_concurrency)
        )

    def _discover_files(self) -> List[Tuple[Optional[str], Path]]:
        discovered: List[Tuple[Optional[str], Path]] = []

        data_dir = self.repo_root / "data"
        if data_dir.is_dir():
            for root, dirs, files in os.walk(str(data_dir)):
                dirs.sort()
                if "blackhole" in files:
                    source_id = Path(root).relative_to(self.repo_root).as_posix()
                    if source_id != "data":
                        discovered.append((None, Path(root) / "blackhole"))

        extensions_dir = self.repo_root / "extensions"
        if extensions_dir.is_dir():
            for category in sorted(
                extensions_dir.iterdir(), key=lambda item: item.name
            ):
                if not category.is_dir() or category.name.startswith("."):
                    continue
                for root, dirs, files in os.walk(str(category)):
                    dirs.sort()
                    if "blackhole" in files:
                        discovered.append(
                            (category.name, Path(root) / "blackhole")
                        )

        discovered.sort(key=lambda item: (item[0] or "", str(item[1])))
        return discovered

    def _source_ref(
        self,
        directory: Path,
        kind: str,
        extension: Optional[str],
    ) -> SourceRef:
        metadata = load_json_object(directory / "update.json") or {}
        source_id = directory.relative_to(self.repo_root).as_posix()
        return {
            "source_id": source_id,
            "name": as_text(metadata.get("name")) or directory.name,
            "kind": kind,
            "extension": extension or "",
        }

    def _fingerprint_for(self, files: List[Tuple[Optional[str], Path]]) -> Tuple:
        items = []
        for extension, path in files:
            directory = path.parent
            update_path = directory / "update.json"
            for candidate in (path, update_path):
                try:
                    stat = candidate.stat()
                    items.append(
                        (
                            extension or "",
                            candidate.relative_to(self.repo_root).as_posix(),
                            stat.st_mtime_ns,
                            stat.st_size,
                        )
                    )
                except OSError:
                    items.append(
                        (
                            extension or "",
                            candidate.relative_to(self.repo_root).as_posix(),
                            -1,
                            -1,
                        )
                    )
        return tuple(items)

    def _rebuild(self, files: List[Tuple[Optional[str], Path]]) -> None:
        base_index: Dict[str, List[SourceRef]] = {}
        extension_indexes: Dict[str, Dict[str, List[SourceRef]]] = {}

        for extension, path in files:
            directory = path.parent
            if extension is None:
                ref = self._source_ref(directory, "base", None)
                target = base_index
            else:
                ref = self._source_ref(directory, "extension", extension)
                target = extension_indexes.setdefault(extension, {})
            try:
                with path.open("r", encoding="utf-8", errors="replace") as handle:
                    for line in handle:
                        domain = domain_from_rule_line(line)
                        if domain is None:
                            continue
                        refs = target.setdefault(domain, [])
                        if not refs or refs[-1]["source_id"] != ref["source_id"]:
                            refs.append(ref)
            except OSError:
                continue

        for refs_by_domain in list(base_index.values()):
            refs_by_domain.sort(key=lambda item: item["source_id"])
        for index in extension_indexes.values():
            for refs_by_domain in index.values():
                refs_by_domain.sort(key=lambda item: item["source_id"])

        self._base_index = base_index
        self._extension_indexes = extension_indexes

    def _ensure_index(self) -> None:
        files = self._discover_files()
        fingerprint = self._fingerprint_for(files)
        if fingerprint == self._fingerprint:
            return
        with self._lock:
            files = self._discover_files()
            fingerprint = self._fingerprint_for(files)
            if fingerprint == self._fingerprint:
                return
            self._rebuild(files)
            self._fingerprint = fingerprint

    def source_count(self) -> int:
        self._ensure_index()
        count = set()
        for refs in self._base_index.values():
            for ref in refs:
                count.add(ref["source_id"])
        for index in self._extension_indexes.values():
            for refs in index.values():
                for ref in refs:
                    count.add(ref["source_id"])
        return len(count)

    def check(self, request: CheckRequest) -> CheckResponse:
        if len(request.domains) > self.settings.max_domains_per_check:
            raise OptionValidationError(
                "At most {} domains can be checked per request".format(
                    self.settings.max_domains_per_check
                )
            )

        available = set(self.catalog.extension_ids())
        unknown = sorted(
            set(request.extensions).difference(available)
        )
        if unknown:
            raise OptionValidationError(
                "Unknown extensions: {}".format(", ".join(unknown))
            )

        selected_extensions = sorted(set(request.extensions))
        variant = (
            "base"
            if not selected_extensions
            else "-".join(selected_extensions)
        )

        if not self._semaphore.acquire(
            timeout=self.settings.check_timeout_seconds
        ):
            raise ServiceBusyError("Domain checker is busy; try again shortly")
        try:
            self._ensure_index()
            results: List[CheckResult] = []
            blocked_total = 0

            for raw_domain in request.domains:
                domain, error = normalize_query_domain(raw_domain)
                if error is not None or domain is None:
                    results.append(
                        CheckResult(
                            query=raw_domain,
                            domain="",
                            valid=False,
                            error=error or "Invalid domain",
                            blocked=False,
                            blocked_by=[],
                            matches=[],
                        )
                    )
                    continue

                refs: List[SourceRef] = list(
                    self._base_index.get(domain, [])
                )
                for extension in selected_extensions:
                    extension_index = self._extension_indexes.get(
                        extension, {}
                    )
                    refs.extend(extension_index.get(domain, []))

                matches: List[CheckMatch] = []
                seen: Set[str] = set()
                blocked_by: List[str] = []
                for ref in refs:
                    source_id = ref["source_id"]
                    if source_id in seen:
                        continue
                    seen.add(source_id)
                    matches.append(
                        CheckMatch(
                            source_id=source_id,
                            name=ref["name"],
                            kind=ref["kind"],  # type: ignore[arg-type]
                            extension=ref["extension"] or None,
                        )
                    )
                    category = (
                        "base" if ref["kind"] == "base" else ref["extension"]
                    )
                    if category and category not in blocked_by:
                        blocked_by.append(category)

                if "base" in blocked_by:
                    blocked_by = ["base"] + sorted(
                        item for item in blocked_by if item != "base"
                    )
                else:
                    blocked_by = sorted(blocked_by)

                blocked = bool(matches)
                if blocked:
                    blocked_total += 1
                results.append(
                    CheckResult(
                        query=raw_domain,
                        domain=domain,
                        valid=True,
                        error=None,
                        blocked=blocked,
                        blocked_by=blocked_by,
                        matches=matches,
                    )
                )

            return CheckResponse(
                results=results,
                selected_extensions=selected_extensions,
                variant=variant,
                total_checked=len(results),
                total_blocked=blocked_total,
            )
        finally:
            self._semaphore.release()
