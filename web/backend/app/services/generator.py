"""Isolated blackhole generation backed by the existing src package."""

import hashlib
import json
import os
import secrets
import shutil
import tempfile
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.models.schemas import GenerateRequest
from app.services.catalog import CatalogService
from app.services.errors import (
    OptionValidationError,
    OutputTooLargeError,
    ServiceBusyError,
)
from app.settings import WebSettings
from src import settings as generator_settings
from src import update as generator_update


@dataclass
class GeneratedFile:
    content: bytes
    rule_count: int
    size_bytes: int
    warnings: List[str] = field(default_factory=list)
    extensions: List[str] = field(default_factory=list)
    filename: str = "blackhole"
    content_type: str = "text/plain; charset=utf-8"


@dataclass
class StoredDownload:
    content: bytes
    filename: str
    content_type: str
    rule_count: int
    size_bytes: int
    warnings: List[str]
    expires_at: float


class GeneratedFileStore:
    """Short-lived in-memory store for generated file downloads."""

    def __init__(self, ttl_seconds: int, max_entries: int, max_bytes: int):
        self.ttl_seconds = ttl_seconds
        self.max_entries = max(0, max_entries)
        self.max_bytes = max(0, max_bytes)
        self._lock = threading.Lock()
        self._entries: "OrderedDict[str, StoredDownload]" = OrderedDict()
        self._total_bytes = 0

    def _purge_expired(self, now: float) -> None:
        expired = [
            token
            for token, entry in self._entries.items()
            if entry.expires_at <= now
        ]
        for token in expired:
            entry = self._entries.pop(token)
            self._total_bytes -= len(entry.content)

    def put(self, generated: GeneratedFile) -> str:
        if len(generated.content) > self.max_bytes:
            raise OutputTooLargeError(
                "Generated file is too large for the download store"
            )
        now = time.monotonic()
        with self._lock:
            self._purge_expired(now)
            while self._entries and (
                len(self._entries) >= self.max_entries
                or self._total_bytes + len(generated.content) > self.max_bytes
            ):
                _, old = self._entries.popitem(last=False)
                self._total_bytes -= len(old.content)
            token = secrets.token_urlsafe(18)
            while token in self._entries:
                token = secrets.token_urlsafe(18)
            entry = StoredDownload(
                content=generated.content,
                filename=generated.filename,
                content_type=generated.content_type,
                rule_count=generated.rule_count,
                size_bytes=generated.size_bytes,
                warnings=list(generated.warnings),
                expires_at=now + self.ttl_seconds,
            )
            self._entries[token] = entry
            self._total_bytes += len(generated.content)
            return token

    def get(self, token: str) -> Optional[StoredDownload]:
        now = time.monotonic()
        with self._lock:
            self._purge_expired(now)
            entry = self._entries.get(token)
            if entry is None:
                return None
            return entry


class GenerationService:
    """Generate files in temporary workspaces with validation and caching."""

    def __init__(
        self,
        repo_root: Path,
        settings: WebSettings,
        catalog: CatalogService,
    ):
        self.repo_root = Path(repo_root)
        self.settings = settings
        self.catalog = catalog
        self._semaphore = threading.BoundedSemaphore(
            max(1, settings.generate_concurrency)
        )
        self._cache_lock = threading.Lock()
        self._cache: "OrderedDict[Tuple[str, str], GeneratedFile]" = OrderedDict()
        self.downloads = GeneratedFileStore(
            ttl_seconds=settings.download_ttl_seconds,
            max_entries=settings.download_max_entries,
            max_bytes=settings.download_max_bytes,
        )

    def _copy_optional_input(self, workspace: Path, name: str) -> None:
        for source_name in (name, name + ".example"):
            source = self.repo_root / source_name
            if source.is_file():
                shutil.copyfile(str(source), str(workspace / source_name))

    def _repo_fingerprint(self, extensions: List[str]) -> str:
        selected = set(extensions)
        items = []
        for root_name in ("data", "extensions"):
            root_dir = self.repo_root / root_name
            if not root_dir.is_dir():
                continue
            for root, dirs, files in os.walk(str(root_dir)):
                dirs.sort()
                root_path = Path(root)
                if root_name == "extensions":
                    relative_parts = root_path.relative_to(root_dir).parts
                    if relative_parts and relative_parts[0] not in selected:
                        continue
                for filename in sorted(files):
                    if filename not in ("blackhole", "update.json"):
                        continue
                    path = root_path / filename
                    try:
                        stat = path.stat()
                        items.append(
                            (
                                path.relative_to(self.repo_root).as_posix(),
                                stat.st_mtime_ns,
                                stat.st_size,
                            )
                        )
                    except OSError:
                        continue
        for name in ("blacklist", "whitelist", "myblackhole"):
            for candidate_name in (name, name + ".example"):
                path = self.repo_root / candidate_name
                if not path.is_file():
                    continue
                try:
                    stat = path.stat()
                    items.append(
                        (
                            candidate_name,
                            stat.st_mtime_ns,
                            stat.st_size,
                        )
                    )
                except OSError:
                    continue
        return hashlib.sha256(repr(sorted(items)).encode("utf-8")).hexdigest()

    def _options_key(
        self,
        request: GenerateRequest,
        extensions: List[str],
    ) -> str:
        options = {
            "target_ip": request.target_ip,
            "extensions": extensions,
            "skip_static_blackhole": request.skip_static_blackhole,
            "compress": request.compress,
            "minimise": request.minimise,
            "nounifiedblackhole": request.nounifiedblackhole,
            "keepdomaincomments": request.keepdomaincomments,
        }
        return json.dumps(options, sort_keys=True)

    def _warnings(
        self,
        request: GenerateRequest,
        extensions: List[str],
        rule_count: int,
    ) -> List[str]:
        warnings: List[str] = []
        if request.nounifiedblackhole and not extensions:
            warnings.append(
                "No unified blackhole or extensions were selected; "
                "output may only contain custom blacklist entries."
            )
        if rule_count == 0:
            warnings.append(
                "No blackhole rules were generated from the selected inputs."
            )
        return warnings

    def _generate_uncached(
        self,
        request: GenerateRequest,
        extensions: List[str],
    ) -> GeneratedFile:
        with tempfile.TemporaryDirectory(prefix="blackhole-web-") as temp_dir:
            workspace = Path(temp_dir)
            for name in ("blacklist", "whitelist", "myblackhole"):
                self._copy_optional_input(workspace, name)
            output_dir = workspace / "out"
            output_dir.mkdir()

            settings = generator_settings.get_defaults(str(self.repo_root))
            settings.update(
                {
                    "basedirpath": str(workspace),
                    "outputpath": str(output_dir),
                    "outputsubfolder": "",
                    "datapath": str(self.repo_root / "data"),
                    "extensionspath": str(self.repo_root / "extensions"),
                    "extensions": extensions,
                    "blacklistfile": str(workspace / "blacklist"),
                    "whitelistfile": str(workspace / "whitelist"),
                    "readmedatafilename": str(workspace / "readmeData.json"),
                    "readmetemplate": str(
                        self.repo_root / "readme_template.md"
                    ),
                    "sourcesdata": [],
                    "exclusionregexes": [],
                    "exclusions": [],
                    "targetip": request.target_ip,
                    "skipstaticblackhole": request.skip_static_blackhole,
                    "compress": request.compress,
                    "minimise": request.minimise,
                    "nounifiedblackhole": request.nounifiedblackhole,
                    "keepdomaincomments": request.keepdomaincomments,
                    "backup": False,
                    "replace": False,
                    "freshen": False,
                    "nogendata": True,
                    "hostfilename": "blackhole",
                    "sourcedatafilename": "update.json",
                }
            )

            result = generator_update.generate_blackhole(
                settings,
                exclusion_regexes=[],
                sources_data=None,
                update_readme=False,
            )
            output_path = Path(result["path"])
            size_bytes = output_path.stat().st_size
            if size_bytes > self.settings.max_generated_bytes:
                raise OutputTooLargeError(
                    "Generated file exceeds the maximum allowed size"
                )
            content = output_path.read_bytes()

        rule_count = int(result["numberofrules"])
        return GeneratedFile(
            content=content,
            rule_count=rule_count,
            size_bytes=len(content),
            warnings=self._warnings(request, extensions, rule_count),
            extensions=extensions,
        )

    def generate(self, request: GenerateRequest) -> GeneratedFile:
        available = set(self.catalog.extension_ids())
        unknown = sorted(set(request.extensions).difference(available))
        if unknown:
            raise OptionValidationError(
                "Unknown extensions: {}".format(", ".join(unknown))
            )
        if request.compress and request.minimise:
            raise OptionValidationError(
                "compress and minimise cannot both be true"
            )
        extensions = sorted(set(request.extensions))
        key = (
            self._options_key(request, extensions),
            self._repo_fingerprint(extensions),
        )

        with self._cache_lock:
            cached = self._cache.get(key)
            if cached is not None:
                self._cache.move_to_end(key)
                return cached

        if not self._semaphore.acquire(
            timeout=self.settings.generate_timeout_seconds
        ):
            raise ServiceBusyError("Generation is busy; try again shortly")
        try:
            with self._cache_lock:
                cached = self._cache.get(key)
                if cached is not None:
                    self._cache.move_to_end(key)
                    return cached
            generated = self._generate_uncached(request, extensions)
            if self.settings.generation_cache_entries > 0:
                with self._cache_lock:
                    self._cache[key] = generated
                    self._cache.move_to_end(key)
                    while (
                        len(self._cache)
                        > self.settings.generation_cache_entries
                    ):
                        self._cache.popitem(last=False)
            return generated
        finally:
            self._semaphore.release()

    def preview(self, generated: GeneratedFile) -> Tuple[str, bool]:
        text = generated.content.decode("utf-8", errors="replace")
        limit = max(0, self.settings.preview_chars)
        if len(text) <= limit:
            return text, False
        return text[:limit], True

    def store(self, generated: GeneratedFile) -> str:
        return self.downloads.put(generated)

    def get_download(self, token: str) -> Optional[StoredDownload]:
        return self.downloads.get(token)
