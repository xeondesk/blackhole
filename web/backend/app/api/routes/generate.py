"""Generation and generated-file download endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response

from app.api.deps import get_generator, get_settings
from app.models.schemas import GenerateRequest, GenerateResponse
from app.services.generator import GenerationService
from app.settings import WebSettings

router = APIRouter()


def _attachment_headers(
    filename: str,
    rule_count: int,
) -> dict:
    return {
        "Content-Disposition": 'attachment; filename="{}"'.format(filename),
        "Cache-Control": "no-store",
        "X-Blackhole-Rule-Count": str(rule_count),
    }


@router.post("/generate", response_model=GenerateResponse)
def generate_blackhole(
    payload: GenerateRequest,
    download: bool = Query(default=False),
    service: GenerationService = Depends(get_generator),
    settings: WebSettings = Depends(get_settings),
):
    generated = service.generate(payload)
    if download:
        return Response(
            content=generated.content,
            media_type=generated.content_type,
            headers=_attachment_headers(generated.filename, generated.rule_count),
        )

    token = service.store(generated)
    preview, truncated = service.preview(generated)
    return GenerateResponse(
        filename=generated.filename,
        content_type=generated.content_type,
        rule_count=generated.rule_count,
        size_bytes=generated.size_bytes,
        warnings=generated.warnings,
        download_url="/api/generate/{}/download".format(token),
        preview=preview,
        preview_truncated=truncated,
        extensions=generated.extensions,
        expires_in_seconds=settings.download_ttl_seconds,
    )


@router.get("/generate/{token}/download")
def download_generated(
    token: str,
    service: GenerationService = Depends(get_generator),
) -> Response:
    stored = service.get_download(token)
    if stored is None:
        raise HTTPException(
            status_code=404,
            detail="Generated file not found or expired",
        )
    headers = _attachment_headers(stored.filename, stored.rule_count)
    if stored.warnings:
        headers["X-Blackhole-Warnings"] = str(len(stored.warnings))
    return Response(
        content=stored.content,
        media_type=stored.content_type,
        headers=headers,
    )
