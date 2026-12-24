"""Pre-generated blackhole variant metadata and file resolution."""

import urllib.parse
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from app.models.schemas import (
    Variant,
    VariantSourceMetadata,
    VariantsResponse,
)
from app.services.common import as_bool, as_text, iso_from_timestamp, load_json_object


class VariantService:
    """Read variants from readmeData.json and the pre-generated files."""

    def __init__(self, repo_root: Path):
        self.repo_root = Path(repo_root)

    def _readme_data(self) -> Dict[str, dict]:
        data = load_json_object(self.repo_root / "readmeData.json")
        if not isinstance(data, dict):
            return {}
        return {
            key: value
            for key, value in data.items()
            if isinstance(value, dict)
        }

    @staticmethod
    def _parse_key(key: str, no_unified: bool) -> Tuple[List[str], bool]:
        if key == "base":
            return [], no_unified
        only = key.endswith("-only")
        base_key = key[: -len("-only")] if only else key
        extensions = [part for part in base_key.split("-") if part]
        return extensions, no_unified or only

    @staticmethod
    def _safe_location(location: str) -> Optional[str]:
        normalized = location.replace("\\", "/").strip()
        while normalized.startswith("./"):
            normalized = normalized[2:]
        normalized = normalized.lstrip("/")
        if not normalized:
            return ""
        parts = normalized.split("/")
        if any(part in ("", ".", "..") for part in parts[:-1]):
            return None
        if any(part == ".." for part in parts):
            return None
        return normalized.rstrip("/") + "/"

    def _build_variant(self, key: str, data: dict) -> Optional[Variant]:
        location = self._safe_location(as_text(data.get("location")))
        if location is None:
            return None
        base_dir = self.repo_root / location if location else self.repo_root
        blackhole_path = base_dir / "blackhole"
        if not blackhole_path.is_file():
            return None
        readme_path = base_dir / "readme.md"
        try:
            size_bytes = blackhole_path.stat().st_size
            updated_at = iso_from_timestamp(blackhole_path.stat().st_mtime)
        except OSError:
            return None

        try:
            entries = int(data.get("entries", 0))
        except (TypeError, ValueError):
            entries = 0

        extensions, no_unified = self._parse_key(
            key, as_bool(data.get("no_unified_blackhole", False))
        )

        sources: List[VariantSourceMetadata] = []
        raw_sources = data.get("sourcesdata", [])
        if isinstance(raw_sources, list):
            for source in raw_sources:
                if not isinstance(source, dict):
                    continue
                sources.append(
                    VariantSourceMetadata(
                        name=as_text(source.get("name")),
                        description=as_text(source.get("description")),
                        homeurl=as_text(source.get("homeurl")),
                        frequency=as_text(source.get("frequency")),
                        issues=as_text(source.get("issues")),
                        url=as_text(source.get("url")),
                        license=as_text(source.get("license")),
                        paused=as_bool(source.get("pause", False)),
                    )
                )

        encoded_id = urllib.parse.quote(key, safe="")
        return Variant(
            id=key,
            extensions=extensions,
            no_unified_blackhole=no_unified,
            entries=entries,
            size_bytes=size_bytes,
            location=location,
            updated_at=updated_at,
            sources=sources,
            has_readme=readme_path.is_file(),
            download_url="/api/variants/{}/blackhole".format(encoded_id),
            readme_url="/api/variants/{}/readme".format(encoded_id),
        )

    def list_variants(self) -> VariantsResponse:
        variants: List[Variant] = []
        data = self._readme_data()
        for key in sorted(data):
            variant = self._build_variant(key, data[key])
            if variant is not None:
                variants.append(variant)
        return VariantsResponse(variants=variants, total=len(variants))

    def get_variant(self, variant_id: str) -> Optional[Variant]:
        data = self._readme_data()
        if variant_id not in data:
            return None
        return self._build_variant(variant_id, data[variant_id])

    def _artifact_path(self, variant_id: str, filename: str) -> Optional[Path]:
        data = self._readme_data()
        if variant_id not in data:
            return None
        location = self._safe_location(as_text(data[variant_id].get("location")))
        if location is None:
            return None
        base_dir = self.repo_root / location if location else self.repo_root
        path = base_dir / filename
        if not path.is_file():
            return None
        return path

    def blackhole_path(self, variant_id: str) -> Optional[Path]:
        return self._artifact_path(variant_id, "blackhole")

    def readme_path(self, variant_id: str) -> Optional[Path]:
        return self._artifact_path(variant_id, "readme.md")
