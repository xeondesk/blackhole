"""Source and extension metadata catalog."""

import os
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.models.schemas import (
    ExtensionInfo,
    SourceMetadata,
    SourcesResponse,
)
from app.services.common import (
    as_bool,
    as_text,
    latest_mtime,
    load_json_object,
)


class CatalogService:
    """Discover base sources and extension metadata from update.json files."""

    def __init__(self, repo_root: Path):
        self.repo_root = Path(repo_root)

    def _build_source(
        self,
        directory: Path,
        kind: str,
        extension: Optional[str],
    ) -> Optional[SourceMetadata]:
        update_path = directory / "update.json"
        blackhole_path = directory / "blackhole"
        data = load_json_object(update_path)
        if data is None and not blackhole_path.is_file():
            return None
        data = data or {}

        source_id = directory.relative_to(self.repo_root).as_posix()

        return SourceMetadata(
            id=source_id,
            kind=kind,  # type: ignore[arg-type]
            extension=extension,
            name=as_text(data.get("name")) or directory.name,
            description=as_text(data.get("description")),
            homeurl=as_text(data.get("homeurl")),
            frequency=as_text(data.get("frequency")),
            issues=as_text(data.get("issues")),
            url=as_text(data.get("url")),
            license=as_text(data.get("license")),
            paused=as_bool(data.get("pause", False)),
            last_updated=latest_mtime([update_path, blackhole_path]),
        )

    def _base_sources(self) -> List[SourceMetadata]:
        data_dir = self.repo_root / "data"
        if not data_dir.is_dir():
            return []
        sources: List[SourceMetadata] = []
        for entry in sorted(data_dir.iterdir(), key=lambda item: item.name):
            if not entry.is_dir() or entry.name.startswith("."):
                continue
            source = self._build_source(entry, kind="base", extension=None)
            if source is not None:
                sources.append(source)
        return sources

    def _extension_catalog(self) -> Tuple[List[SourceMetadata], List[ExtensionInfo]]:
        extensions_dir = self.repo_root / "extensions"
        if not extensions_dir.is_dir():
            return [], []

        sources: List[SourceMetadata] = []
        extensions: List[ExtensionInfo] = []

        for category_dir in sorted(
            extensions_dir.iterdir(), key=lambda item: item.name
        ):
            if not category_dir.is_dir() or category_dir.name.startswith("."):
                continue
            category_id = category_dir.name
            category_meta = load_json_object(category_dir / "update.json") or {}
            category_sources: List[SourceMetadata] = []

            for root, dirs, files in os.walk(str(category_dir)):
                dirs.sort()
                root_path = Path(root)
                if root_path.name.startswith("."):
                    continue
                if "update.json" not in files and "blackhole" not in files:
                    continue
                source = self._build_source(
                    root_path,
                    kind="extension",
                    extension=category_id,
                )
                if source is None:
                    continue
                category_sources.append(source)
                sources.append(source)

            category_sources.sort(key=lambda item: item.id)
            updated = [source.last_updated for source in category_sources]
            updated = [value for value in updated if value]
            extensions.append(
                ExtensionInfo(
                    id=category_id,
                    name=as_text(category_meta.get("name")) or category_id,
                    description=as_text(category_meta.get("description")),
                    source_ids=[source.id for source in category_sources],
                    last_updated=max(updated) if updated else None,
                )
            )

        return sources, extensions

    def list_sources(self) -> SourcesResponse:
        base_sources = self._base_sources()
        extension_sources, extensions = self._extension_catalog()
        return SourcesResponse(
            sources=base_sources + extension_sources,
            extensions=extensions,
        )

    def get_source(self, source_id: str) -> Optional[SourceMetadata]:
        normalized = source_id.strip().strip("/")
        if not normalized or ".." in normalized.split("/"):
            return None
        for source in self.list_sources().sources:
            if source.id == normalized:
                return source
        return None

    def source_map(self) -> Dict[str, SourceMetadata]:
        return {source.id: source for source in self.list_sources().sources}

    def extension_ids(self) -> List[str]:
        extensions_dir = self.repo_root / "extensions"
        if not extensions_dir.is_dir():
            return []
        return sorted(
            entry.name
            for entry in extensions_dir.iterdir()
            if entry.is_dir() and not entry.name.startswith(".")
        )
