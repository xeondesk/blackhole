"""FastAPI application entry point for the blackhole web apps."""

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import (
    check,
    generate,
    health,
    sources,
    stats,
    variants,
)
from app.middleware import SlidingWindowRateLimiter, WebMiddleware
from app.services.catalog import CatalogService
from app.services.checker import CheckerService
from app.services.errors import ServiceError
from app.services.generator import GenerationService
from app.services.stats import StatsService
from app.services.variants import VariantService
from app.settings import WebSettings, load_settings


def create_app(settings: Optional[WebSettings] = None) -> FastAPI:
    settings = settings or load_settings()

    app = FastAPI(
        title="Blackhole Web API",
        version=settings.app_version,
        description=(
            "Read-only catalog, variant, stats, domain checking, and isolated "
            "blackhole generation APIs backed by the repository src package."
        ),
    )

    catalog = CatalogService(settings.repo_root)
    variant_service = VariantService(settings.repo_root)
    stats_service = StatsService(settings.repo_root, catalog, variant_service)
    generator = GenerationService(settings.repo_root, settings, catalog)
    checker = CheckerService(settings.repo_root, catalog, settings)

    app.state.settings = settings
    app.state.catalog = catalog
    app.state.variants = variant_service
    app.state.stats = stats_service
    app.state.generator = generator
    app.state.checker = checker
    app.state.rate_limiter = SlidingWindowRateLimiter(
        settings.rate_limit_requests,
        settings.rate_limit_window_seconds,
    )

    app.add_middleware(WebMiddleware)
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=False,
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["Content-Type"],
            max_age=600,
        )

    @app.exception_handler(ServiceError)
    async def _service_error_handler(request, exc: ServiceError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": str(exc)},
        )

    api_prefix = "/api"
    app.include_router(health.router, prefix=api_prefix, tags=["health"])
    app.include_router(sources.router, prefix=api_prefix, tags=["sources"])
    app.include_router(variants.router, prefix=api_prefix, tags=["variants"])
    app.include_router(stats.router, prefix=api_prefix, tags=["stats"])
    app.include_router(generate.router, prefix=api_prefix, tags=["generate"])
    app.include_router(check.router, prefix=api_prefix, tags=["check"])

    dist = Path(settings.frontend_dist)
    if dist.is_dir():
        assets_dir = dist / "assets"
        if assets_dir.is_dir():
            app.mount(
                "/assets",
                StaticFiles(directory=str(assets_dir)),
                name="assets",
            )

    @app.get("/{full_path:path}", include_in_schema=False)
    def frontend_fallback(full_path: str):
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")

        if dist.is_dir() and (dist / "index.html").is_file():
            dist_resolved = dist.resolve()
            if full_path:
                candidate = (dist / full_path).resolve()
                try:
                    candidate.relative_to(dist_resolved)
                except ValueError:
                    raise HTTPException(status_code=404, detail="Not found")
                if candidate.is_file():
                    return FileResponse(str(candidate))
            return FileResponse(
                str(dist / "index.html"),
                media_type="text/html; charset=utf-8",
                headers={"Cache-Control": "no-cache"},
            )

        if not full_path:
            return {
                "name": "Blackhole Web API",
                "version": settings.app_version,
                "docs": "/docs",
                "health": "/api/health",
            }
        raise HTTPException(status_code=404, detail="Not found")

    return app


app = create_app()
