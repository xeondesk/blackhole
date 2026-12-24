"""Variant browser and download endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.api.deps import get_variants
from app.models.schemas import Variant, VariantsResponse
from app.services.variants import VariantService

router = APIRouter()


@router.get("/variants", response_model=VariantsResponse)
def list_variants(
    variants: VariantService = Depends(get_variants),
) -> VariantsResponse:
    return variants.list_variants()


@router.get("/variants/{variant_id}", response_model=Variant)
def get_variant(
    variant_id: str,
    variants: VariantService = Depends(get_variants),
) -> Variant:
    variant = variants.get_variant(variant_id)
    if variant is None:
        raise HTTPException(status_code=404, detail="Variant not found")
    return variant


@router.get("/variants/{variant_id}/blackhole")
def download_variant(
    variant_id: str,
    variants: VariantService = Depends(get_variants),
) -> FileResponse:
    path = variants.blackhole_path(variant_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Variant not found")
    return FileResponse(
        str(path),
        media_type="text/plain; charset=utf-8",
        filename="blackhole-{}.txt".format(variant_id),
        headers={"Cache-Control": "public, max-age=300"},
    )


@router.get("/variants/{variant_id}/readme")
def download_variant_readme(
    variant_id: str,
    variants: VariantService = Depends(get_variants),
) -> FileResponse:
    path = variants.readme_path(variant_id)
    if path is None:
        raise HTTPException(status_code=404, detail="Variant readme not found")
    return FileResponse(
        str(path),
        media_type="text/markdown; charset=utf-8",
        filename="readme-{}.md".format(variant_id),
        headers={"Cache-Control": "public, max-age=300"},
    )
