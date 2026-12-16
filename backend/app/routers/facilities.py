"""Facility API endpoints with strict validation, caching, and data minimization."""

from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from typing import Optional

from cachetools import TTLCache
from fastapi import APIRouter, Depends, HTTPException, Query

from app.config import Settings, get_settings
from app.repositories.base import FacilityRepository
from app.repositories.csv_repo import CsvFacilityRepository
from app.repositories.impala_repo import DOMAIN_FACT_TABLES, ImpalaFacilityRepository
from app.repositories.static_catalog import load_static_catalog
from app.services.extractor import run_static_extraction
from app.schemas.facility import (
    FacilityDetail,
    FacilityFilterQuery,
    FacilityListResponse,
    FilterOptionsResponse,
)

router = APIRouter(prefix="/api/v1", tags=["facilities"])

_cache: TTLCache[str, object] = TTLCache(maxsize=256, ttl=30)


@lru_cache
def _get_repo_singleton(data_source: str, csv_path: str) -> FacilityRepository:
    settings = get_settings()
    if data_source == "impala":
        return ImpalaFacilityRepository(settings)
    return CsvFacilityRepository(settings.sample_csv_path)


def get_repository(settings: Settings = Depends(get_settings)) -> FacilityRepository:
    return _get_repo_singleton(settings.data_source, str(settings.sample_csv_path))


@router.get("/health")
def health_check(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    return {
        "status": "ok",
        "data_source": settings.data_source,
        "auth_mechanism": settings.impala_auth_mechanism if settings.data_source == "impala" else "local_csv",
    }


@router.get("/health/validate-facts")
def validate_facts(
    repo: FacilityRepository = Depends(get_repository),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    """Validate coverage of generic vs. domain-specific Community 360 fact tables."""
    if isinstance(repo, ImpalaFacilityRepository):
        return {
            "data_source": "impala",
            "tables": repo.validate_fact_coverage(),
        }
    return {
        "data_source": settings.data_source,
        "note": "Live fact table counts require DATA_SOURCE=impala; listing validated schema tables.",
        "consolidated_tables": DOMAIN_FACT_TABLES,
    }


@router.get("/catalog")
def get_static_catalog(settings: Settings = Depends(get_settings)) -> dict[str, object]:
    """Return static category/sub-type/district metadata from extract_category_types.sql."""
    return load_static_catalog(settings.static_catalog_path)


@router.get("/extract/refresh")
def refresh_static_extract(
    write_files: bool = Query(default=True),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    """Crontab-friendly GET endpoint to extract fresh data, update static JSON/CSV, and report stats."""
    result = run_static_extraction(settings, write_files=write_files)
    _cache.clear()
    return result


@router.get("/facilities", response_model=FacilityListResponse)
def list_facilities(
    district: Optional[str] = Query(default=None, max_length=100),
    mandal: Optional[str] = Query(default=None, max_length=100),
    city: Optional[str] = Query(default=None, max_length=120),
    category: Optional[str] = Query(default=None, max_length=80),
    sub_type: Optional[str] = Query(default=None, max_length=120),
    status: Optional[str] = Query(default=None, max_length=40),
    search: Optional[str] = Query(default=None, max_length=100),
    mapped_only: bool = Query(default=False),
    verified_only: bool = Query(default=False),
    sort_by: str = Query(default="name", pattern="^(name|utilization|population)$"),
    limit: Optional[int] = Query(default=None, ge=1),
    repo: FacilityRepository = Depends(get_repository),
    settings: Settings = Depends(get_settings),
) -> FacilityListResponse:
    query = FacilityFilterQuery(
        district=district,
        mandal=mandal,
        city=city,
        category=category,
        sub_type=sub_type,
        status=status,
        search=search,
        mapped_only=mapped_only,
        verified_only=verified_only,
        sort_by=sort_by,
        limit=limit,
    )
    cache_key = f"list:{query.model_dump_json()}"
    cached = _cache.get(cache_key)
    if cached is not None:
        return cached  # type: ignore[return-value]

    items, total = repo.list_facilities(query)
    mapped_count = sum(1 for item in items if item.has_coordinates)
    resp = FacilityListResponse(
        total=total,
        mapped_count=mapped_count,
        data_source=settings.data_source,
        refreshed_at=datetime.now(timezone.utc),
        items=items,
    )
    _cache[cache_key] = resp
    return resp


@router.get("/filters", response_model=FilterOptionsResponse)
def get_filters(
    district: Optional[str] = Query(default=None, max_length=100),
    mandal: Optional[str] = Query(default=None, max_length=100),
    city: Optional[str] = Query(default=None, max_length=120),
    category: Optional[str] = Query(default=None, max_length=80),
    repo: FacilityRepository = Depends(get_repository),
) -> FilterOptionsResponse:
    cache_key = f"filters:{district}:{mandal}:{city}:{category}"
    cached = _cache.get(cache_key)
    if cached is not None:
        return cached  # type: ignore[return-value]

    resp = repo.get_filter_options(district=district, mandal=mandal, city=city, category=category)
    _cache[cache_key] = resp
    return resp


@router.get("/facilities/{canonical_facility_id}", response_model=FacilityDetail)
def get_facility_detail(
    canonical_facility_id: str,
    repo: FacilityRepository = Depends(get_repository),
) -> FacilityDetail:
    detail = repo.get_facility(canonical_facility_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Facility not found")
    return detail
