"""CSV-backed repository for local development using query-impala-380405.csv."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Optional

from app.config import get_settings
from app.repositories.static_catalog import (
    get_static_categories,
    get_static_category_hierarchy,
    get_static_districts,
)
from app.schemas.facility import (
    FacilityDetail,
    FacilityFilterQuery,
    FacilityMapPin,
    FilterHierarchyNode,
    FilterOptionsResponse,
    TownPoint,
)


def _clean_str(val: Optional[str]) -> Optional[str]:
    if val is None:
        return None
    s = val.strip()
    if not s or s.upper() == "NULL":
        return None
    return s


def _clean_float(val: Optional[str]) -> Optional[float]:
    s = _clean_str(val)
    if s is None:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _clean_int(val: Optional[str]) -> Optional[int]:
    s = _clean_str(val)
    if s is None:
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


def _clean_display_name(raw_name: Optional[str], fallback_id: str) -> str:
    s = _clean_str(raw_name)
    if not s:
        return fallback_id
    # Handle pipe-delimited composite names like STORM WATER DRAIN-263712|DR222529|...
    if "|" in s:
        return s.split("|", 1)[0].strip()
    return s


def _extract_city_town(row: dict[str, Optional[str]]) -> Optional[str]:
    for key in ("ulb_name", "village_habitation", "ward_name", "gram_panchayat"):
        v = _clean_str(row.get(key))
        if v:
            return v
    # Fallback: parse locality/town from address_line if structured like "Peddipalle, RODDAM, ANANTAPUR"
    addr = _clean_str(row.get("address_line"))
    if addr and "," in addr:
        parts = [p.strip().strip('"') for p in addr.split(",") if p.strip()]
        if len(parts) >= 2:
            return parts[1].title()
    return None


class CsvFacilityRepository:
    """Loads sample facilities from CSV and serves filtered/minimized projections."""

    def __init__(self, csv_path: Path) -> None:
        self.csv_path = csv_path
        self._records: list[FacilityDetail] = []
        self._by_id: dict[str, FacilityDetail] = {}
        self._load()

    def _load(self) -> None:
        if not self.csv_path.exists():
            return

        records: list[FacilityDetail] = []
        by_id: dict[str, FacilityDetail] = {}

        with self.csv_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                raw_id = _clean_str(row.get("canonical_facility_id")) or "UNKNOWN"
                clean_id = raw_id.split("|", 1)[0].strip()

                lat = _clean_float(row.get("latitude"))
                lon = _clean_float(row.get("longitude"))
                has_coords = (
                    lat is not None
                    and lon is not None
                    and -90.0 <= lat <= 90.0
                    and -180.0 <= lon <= 180.0
                )

                district = _clean_str(row.get("district_name"))
                mandal = _clean_str(row.get("mandal_name"))
                city_town = _extract_city_town(row)
                category = _clean_str(row.get("facility_category")) or "OTHER"

                detail = FacilityDetail(
                    canonical_facility_id=clean_id,
                    facility_name=_clean_display_name(row.get("facility_name"), clean_id),
                    facility_category=category,
                    type_code=_clean_str(row.get("type_code")),
                    type_name=_clean_str(row.get("type_name")),
                    sector=_clean_str(row.get("sector")),
                    governing_department=_clean_str(row.get("governing_department")),
                    operational_status=_clean_str(row.get("operational_status")),
                    verification_status=_clean_str(row.get("verification_status")),
                    condition_grade=_clean_str(row.get("condition_grade")),
                    latitude=lat if has_coords else None,
                    longitude=lon if has_coords else None,
                    has_coordinates=has_coords,
                    district_name=district.title() if district else None,
                    mandal_name=mandal.title() if mandal else None,
                    city_town=city_town.title() if city_town else None,
                    pincode=_clean_str(row.get("pincode")),
                    service_norm_radius_km=_clean_float(row.get("service_norm_radius_km")),
                    footfall=_clean_int(row.get("footfall")),
                    utilization_index=_clean_float(row.get("utilization_index")),
                    total_population_served=_clean_int(row.get("total_population_served")),
                    subtype_classification=_clean_str(row.get("subtype_classification")),
                    managing_authority=_clean_str(row.get("managing_authority")),
                    ownership_type=_clean_str(row.get("ownership_type")),
                    address_line=_clean_str(row.get("address_line")),
                    geohash=_clean_str(row.get("geohash")),
                    h3_index=_clean_str(row.get("h3_index")),
                    lgd_district_code=_clean_str(row.get("lgd_district_code")),
                    lgd_mandal_code=_clean_str(row.get("lgd_mandal_code")),
                    lgd_village_code=_clean_str(row.get("lgd_village_code")),
                    latest_service_period=_clean_str(row.get("latest_service_period")),
                    beneficiaries_served=_clean_int(row.get("beneficiaries_served")),
                    avg_distance_km=_clean_float(row.get("avg_distance_km")),
                    avg_travel_time_min=_clean_float(row.get("avg_travel_time_min")),
                    total_households_served=_clean_int(row.get("total_households_served")),
                    district_population=_clean_int(row.get("district_population")),
                    district_households=_clean_int(row.get("district_households")),
                    district_urbanization_pct=_clean_float(row.get("district_urbanization_pct")),
                )
                records.append(detail)
                by_id[clean_id] = detail

        self._records = records
        self._by_id = by_id

    def _filter_records(self, query: FacilityFilterQuery) -> list[FacilityDetail]:
        items = self._records

        if query.district:
            d = query.district.strip().lower()
            items = [r for r in items if (r.district_name or "").lower() == d]
        if query.mandal:
            m = query.mandal.strip().lower()
            items = [r for r in items if (r.mandal_name or "").lower() == m]
        if query.city:
            c = query.city.strip().lower()
            items = [r for r in items if (r.city_town or "").lower() == c]
        if query.category:
            cat = query.category.strip().lower()
            items = [r for r in items if r.facility_category.lower() == cat]
        if query.sub_type:
            st_sub = query.sub_type.strip().lower()
            items = [
                r
                for r in items
                if (r.type_name or r.subtype_classification or "").lower() == st_sub
            ]
        if query.status:
            st = query.status.strip().lower()
            items = [r for r in items if (r.operational_status or "").lower() == st]
        if query.mapped_only:
            items = [r for r in items if r.has_coordinates]
        if query.verified_only:
            items = [r for r in items if (r.verification_status or "").upper() == "VERIFIED"]
        if query.search:
            q = query.search.strip().lower()
            items = [
                r
                for r in items
                if q in r.facility_name.lower()
                or q in r.canonical_facility_id.lower()
                or q in (r.district_name or "").lower()
                or q in (r.mandal_name or "").lower()
                or q in (r.city_town or "").lower()
            ]

        if query.sort_by == "utilization":
            items = sorted(items, key=lambda r: r.utilization_index or -1.0, reverse=True)
        elif query.sort_by == "population":
            items = sorted(
                items,
                key=lambda r: r.total_population_served or r.district_population or -1,
                reverse=True,
            )
        else:
            items = sorted(items, key=lambda r: r.facility_name.lower())

        return items

    def list_facilities(self, query: FacilityFilterQuery) -> tuple[list[FacilityMapPin], int]:
        filtered = self._filter_records(query)
        total = len(filtered)
        subset = filtered[: query.limit] if query.limit is not None else filtered
        pins = [FacilityMapPin.model_validate(r.model_dump()) for r in subset]
        return pins, total

    def get_facility(self, canonical_facility_id: str) -> Optional[FacilityDetail]:
        return self._by_id.get(canonical_facility_id)

    def get_filter_options(
        self,
        district: Optional[str] = None,
        mandal: Optional[str] = None,
        city: Optional[str] = None,
        category: Optional[str] = None,
    ) -> FilterOptionsResponse:
        all_recs = self._records

        districts = sorted({r.district_name for r in all_recs if r.district_name})

        mandal_pool = (
            [r for r in all_recs if (r.district_name or "").lower() == district.lower()]
            if district
            else all_recs
        )
        mandals = sorted({r.mandal_name for r in mandal_pool if r.mandal_name})

        city_pool = (
            [r for r in mandal_pool if (r.mandal_name or "").lower() == mandal.lower()]
            if mandal
            else mandal_pool
        )
        cities = sorted({r.city_town for r in city_pool if r.city_town})

        categories = sorted({r.facility_category for r in all_recs if r.facility_category})
        statuses = sorted({r.operational_status for r in all_recs if r.operational_status})

        # Build nested hierarchy: District -> Mandal -> City -> Category
        tree: dict[str, dict[str, dict[str, dict[str, int]]]] = defaultdict(
            lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
        )
        # Global Category -> Sub-list (type_name / subtype_classification)
        cat_tree: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        town_coords: dict[tuple[str, str, str], list[tuple[float, float]]] = defaultdict(list)

        for r in all_recs:
            d_name = r.district_name or "Unassigned District"
            m_name = r.mandal_name or "Unassigned Mandal"
            c_name = r.city_town or "Unassigned Area"
            cat_name = r.facility_category or "OTHER"
            sub_name = r.type_name or r.subtype_classification or "General"
            tree[d_name][m_name][c_name][cat_name] += 1
            cat_tree[cat_name][sub_name] += 1

            if r.has_coordinates and r.city_town and r.district_name and r.latitude and r.longitude:
                town_coords[(r.city_town, r.district_name, r.mandal_name or "")].append(
                    (r.latitude, r.longitude)
                )

        hierarchy: list[FilterHierarchyNode] = []
        for d_name in sorted(tree):
            m_nodes: list[FilterHierarchyNode] = []
            d_count = 0
            for m_name in sorted(tree[d_name]):
                c_nodes: list[FilterHierarchyNode] = []
                m_count = 0
                for c_name in sorted(tree[d_name][m_name]):
                    cat_nodes = [
                        FilterHierarchyNode(name=cat_name, count=cnt)
                        for cat_name, cnt in sorted(tree[d_name][m_name][c_name].items())
                    ]
                    c_count = sum(n.count for n in cat_nodes)
                    m_count += c_count
                    c_nodes.append(FilterHierarchyNode(name=c_name, count=c_count, children=cat_nodes))
                d_count += m_count
                m_nodes.append(FilterHierarchyNode(name=m_name, count=m_count, children=c_nodes))
            hierarchy.append(FilterHierarchyNode(name=d_name, count=d_count, children=m_nodes))

        town_points = [
            TownPoint(
                name=t_name,
                district_name=d_name,
                mandal_name=m_name or None,
                latitude=round(sum(p[0] for p in pts) / len(pts), 6),
                longitude=round(sum(p[1] for p in pts) / len(pts), 6),
                facility_count=len(pts),
            )
            for (t_name, d_name, m_name), pts in sorted(town_coords.items())
        ]

        category_hierarchy: list[FilterHierarchyNode] = []
        for cat_name in sorted(cat_tree):
            sub_nodes = [
                FilterHierarchyNode(name=sub_name, count=cnt)
                for sub_name, cnt in sorted(cat_tree[cat_name].items())
            ]
            category_hierarchy.append(
                FilterHierarchyNode(
                    name=cat_name,
                    count=sum(n.count for n in sub_nodes),
                    children=sub_nodes,
                )
            )

        settings = get_settings()
        static_cats = get_static_categories(settings.static_catalog_path)
        static_dists = get_static_districts(settings.static_catalog_path)
        static_cat_hierarchy = get_static_category_hierarchy(settings.static_catalog_path)

        merged_districts = sorted(set(districts) | set(static_dists))
        merged_categories = sorted(set(categories) | set(static_cats))

        return FilterOptionsResponse(
            districts=merged_districts,
            mandals=mandals,
            cities=cities,
            categories=merged_categories,
            statuses=statuses,
            hierarchy=hierarchy,
            category_hierarchy=static_cat_hierarchy or category_hierarchy,
            town_points=town_points,
        )
