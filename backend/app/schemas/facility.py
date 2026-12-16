"""Strict Pydantic schemas enforcing data minimization for the frontend."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class FacilityMapPin(BaseModel):
    """Minimal, non-PII facility representation for map markers and sidebar list."""

    canonical_facility_id: str
    facility_name: str
    facility_category: str
    type_code: Optional[str] = None
    type_name: Optional[str] = None
    sector: Optional[str] = None
    governing_department: Optional[str] = None
    operational_status: Optional[str] = None
    verification_status: Optional[str] = None
    condition_grade: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    has_coordinates: bool = False
    district_name: Optional[str] = None
    mandal_name: Optional[str] = None
    city_town: Optional[str] = None
    pincode: Optional[str] = None
    service_norm_radius_km: Optional[float] = None
    footfall: Optional[int] = None
    utilization_index: Optional[float] = None
    total_population_served: Optional[int] = None
    subtype_classification: Optional[str] = None


class FacilityDetail(FacilityMapPin):
    """Extended non-PII facility detail shown when a user clicks a marker/item."""

    managing_authority: Optional[str] = None
    ownership_type: Optional[str] = None
    address_line: Optional[str] = None
    geohash: Optional[str] = None
    h3_index: Optional[str] = None
    lgd_district_code: Optional[str] = None
    lgd_mandal_code: Optional[str] = None
    lgd_village_code: Optional[str] = None
    latest_service_period: Optional[str] = None
    beneficiaries_served: Optional[int] = None
    avg_distance_km: Optional[float] = None
    avg_travel_time_min: Optional[float] = None
    total_households_served: Optional[int] = None
    district_population: Optional[int] = None
    district_households: Optional[int] = None
    district_urbanization_pct: Optional[float] = None


class FacilityListResponse(BaseModel):
    """Response payload for /api/v1/facilities."""

    total: int
    mapped_count: int
    data_source: str
    refreshed_at: datetime
    items: list[FacilityMapPin]


class FacilityFilterQuery(BaseModel):
    """Validated query parameters to prevent injection and bound payload size."""

    district: Optional[str] = Field(default=None, max_length=100)
    mandal: Optional[str] = Field(default=None, max_length=100)
    city: Optional[str] = Field(default=None, max_length=120)
    category: Optional[str] = Field(default=None, max_length=80)
    sub_type: Optional[str] = Field(default=None, max_length=120)
    status: Optional[str] = Field(default=None, max_length=40)
    search: Optional[str] = Field(default=None, max_length=100)
    mapped_only: bool = False
    verified_only: bool = False
    sort_by: str = Field(default="name", pattern="^(name|utilization|population)$")
    limit: Optional[int] = Field(default=None, ge=1)


class TownPoint(BaseModel):
    """City/Town/Village centroid extracted for map labeling."""

    name: str
    district_name: str
    mandal_name: Optional[str] = None
    latitude: float
    longitude: float
    facility_count: int


class FilterHierarchyNode(BaseModel):
    """Nested tree node for District -> Mandal -> City -> Category -> Facility."""

    name: str
    count: int
    children: list[FilterHierarchyNode] = Field(default_factory=list)


class FilterOptionsResponse(BaseModel):
    """Cascading filter options and summary counts."""

    districts: list[str]
    mandals: list[str]
    cities: list[str]
    categories: list[str]
    statuses: list[str]
    hierarchy: list[FilterHierarchyNode]
    category_hierarchy: list[FilterHierarchyNode] = Field(default_factory=list)
    town_points: list[TownPoint]
