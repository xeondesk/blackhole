"""Source and extension catalog endpoints."""

from fastapi import APIRouter, Depends, HTTPException

from app.api.deps import get_catalog
from app.models.schemas import SourceMetadata, SourcesResponse
from app.services.catalog import CatalogService

router = APIRouter()


@router.get("/sources", response_model=SourcesResponse)
def list_sources(
    catalog: CatalogService = Depends(get_catalog),
) -> SourcesResponse:
    return catalog.list_sources()


@router.get("/sources/{source_id:path}", response_model=SourceMetadata)
def get_source(
    source_id: str,
    catalog: CatalogService = Depends(get_catalog),
) -> SourceMetadata:
    source = catalog.get_source(source_id)
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found")
    return source
