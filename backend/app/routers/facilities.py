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
from app.repositories.impala_repo import ImpalaFacilityRepository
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
    limit: int = Query(default=1000, ge=1, le=5000),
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
