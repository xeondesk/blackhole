"""Statistics derived from readmeData.json, variants, and stats artifacts."""

import re
from pathlib import Path
from typing import Dict, List, Optional

from app.models.schemas import (
    HistoryPoint,
    StatsResponse,
    StatsSummary,
    VariantStat,
)
from app.services.catalog import CatalogService
from app.services.common import iso_now
from app.services.variants import VariantService

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class StatsService:
    def __init__(
        self,
        repo_root: Path,
        catalog: CatalogService,
        variants: VariantService,
    ):
        self.repo_root = Path(repo_root)
        self.catalog = catalog
        self.variants = variants

    def _history(self) -> List[HistoryPoint]:
        stats_path = self.repo_root / "tools" / "stats" / "stats.out"
        if not stats_path.is_file():
            return []
        points: Dict[str, int] = {}
        try:
            with stats_path.open("r", encoding="utf-8", errors="replace") as handle:
                for raw_line in handle:
                    line = raw_line.strip()
                    if "," not in line:
                        continue
                    date_part, entries_part = line.split(",", 1)
                    date_part = date_part.strip()
                    entries_part = entries_part.strip()
                    if not _DATE_RE.fullmatch(date_part):
                        continue
                    try:
                        entries = int(entries_part)
                    except ValueError:
                        continue
                    if entries < 0:
                        continue
                    points[date_part] = entries
        except OSError:
            return []
        return [
            HistoryPoint(date=date, entries=points[date])
            for date in sorted(points)
        ]

    def get_stats(self) -> StatsResponse:
        sources = self.catalog.list_sources()
        variant_response = self.variants.list_variants()
        variants = variant_response.variants

        base_variant = next(
            (item for item in variants if item.id == "base"),
            None,
        )
        if base_variant is None:
            base_variant = next(
                (item for item in variants if item.location == ""),
                None,
            )

        largest: Optional = None
        for item in variants:
            if largest is None or item.entries > largest.entries:
                largest = item

        summary = StatsSummary(
            variants=len(variants),
            extensions=len(sources.extensions),
            base_sources=sum(1 for source in sources.sources if source.kind == "base"),
            extension_sources=sum(
                1 for source in sources.sources if source.kind == "extension"
            ),
            base_entries=base_variant.entries if base_variant else 0,
            largest_variant_id=largest.id if largest else None,
            largest_variant_entries=largest.entries if largest else 0,
            generated_at=iso_now(),
        )
        variant_stats = [
            VariantStat(
                id=item.id,
                entries=item.entries,
                extensions=item.extensions,
                no_unified_blackhole=item.no_unified_blackhole,
                location=item.location,
                size_bytes=item.size_bytes,
                updated_at=item.updated_at,
            )
            for item in variants
        ]
        return StatsResponse(
            summary=summary,
            variants=variant_stats,
            history=self._history(),
        )
