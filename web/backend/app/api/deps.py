"""FastAPI dependency accessors for services stored on app.state."""

from fastapi import Request

from app.services.catalog import CatalogService
from app.services.checker import CheckerService
from app.services.generator import GenerationService
from app.services.stats import StatsService
from app.services.variants import VariantService
from app.settings import WebSettings


def get_settings(request: Request) -> WebSettings:
    return request.app.state.settings


def get_catalog(request: Request) -> CatalogService:
    return request.app.state.catalog


def get_variants(request: Request) -> VariantService:
    return request.app.state.variants


def get_stats(request: Request) -> StatsService:
    return request.app.state.stats


def get_generator(request: Request) -> GenerationService:
    return request.app.state.generator


def get_checker(request: Request) -> CheckerService:
    return request.app.state.checker
