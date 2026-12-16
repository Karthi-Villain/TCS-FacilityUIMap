"""Production Impala repository using Kerberos GSSAPI and parameterized SQL."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Optional

from app.auth.kerberos import get_impala_connection
from app.config import Settings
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

# Domain-specific fact tables validated against DDL Community360.docx
DOMAIN_FACT_TABLES: list[str] = [
    "ap_community360.fact_facility_service",
    "ap_community360.fact_facility_access",
    "ap_community360.fact_facility_service_rbk",
    "ap_community360.fact_facility_access_rbk",
    "ap_community360.fact_facility_service_phc",
    "ap_community360.fact_facility_access_phc",
    "ap_community360.fact_facility_service_fps",
    "ap_community360.fact_facility_access_fps",
    "ap_community360.fact_facility_anaganwadi_service",
    "ap_community360.fact_facility_angwanwadi_access",
    "ap_community360.fact_facility_service_police_station",
    "ap_community360.fact_facility_access_police_station",
    "ap_community360.fact_facility_access_electricity_infra",
    "ap_community360.fact_facility_access_blood_bank",
    "ap_community360.fact_facility_access_community_hostel",
]


class ImpalaFacilityRepository:
    """Queries AP Community 360 & Citizen 360 tables in Impala via Kerberos GSSAPI."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def list_facilities(self, query: FacilityFilterQuery) -> tuple[list[FacilityMapPin], int]:
        where_clauses = ["f.is_current = TRUE", "f.record_status = 'ACTIVE'"]
        params: list[Any] = []

        if query.district:
            where_clauses.append("UPPER(TRIM(g.district_name)) = UPPER(TRIM(%s))")
            params.append(query.district)
        if query.mandal:
            where_clauses.append("UPPER(TRIM(g.mandal_name)) = UPPER(TRIM(%s))")
            params.append(query.mandal)
        if query.city:
            where_clauses.append(
                "UPPER(TRIM(COALESCE(g.ulb_name, g.village_habitation, g.ward_name))) = UPPER(TRIM(%s))"
            )
            params.append(query.city)
        if query.category:
            where_clauses.append("UPPER(TRIM(f.facility_category)) = UPPER(TRIM(%s))")
            params.append(query.category)
        if query.sub_type:
            where_clauses.append("UPPER(TRIM(ft.type_name)) = UPPER(TRIM(%s))")
            params.append(query.sub_type)
        if query.status:
            where_clauses.append("UPPER(TRIM(f.operational_status)) = UPPER(TRIM(%s))")
            params.append(query.status)
        if query.mapped_only:
            where_clauses.append("f.latitude IS NOT NULL AND f.longitude IS NOT NULL")
        if query.verified_only:
            where_clauses.append("UPPER(TRIM(f.verification_status)) = 'VERIFIED'")
        if query.search:
            where_clauses.append(
                "(LOWER(f.facility_name) LIKE LOWER(%s) OR LOWER(f.canonical_facility_id) LIKE LOWER(%s))"
            )
            like_val = f"%{query.search.strip()}%"
            params.extend([like_val, like_val])

        order_map = {
            "name": "f.facility_name ASC",
            "utilization": "utilization_index DESC NULLS LAST",
            "population": "total_population_served DESC NULLS LAST",
        }
        order_sql = order_map.get(query.sort_by, "f.facility_name ASC")
        where_sql = " AND ".join(where_clauses)
        limit_sql = f"LIMIT {int(query.limit)}" if query.limit is not None else ""

        # Consolidated CTEs combining generic fact tables with domain-specific fact tables
        sql = f"""
        WITH latest_service AS (
            SELECT canonical_facility_id, footfall, utilization_index,
                   ROW_NUMBER() OVER (PARTITION BY canonical_facility_id ORDER BY period_date DESC) AS rn
            FROM ap_community360.fact_facility_service
        ),
        latest_rbk_service AS (
            SELECT canonical_facility_id, footfall, utilization_index,
                   ROW_NUMBER() OVER (PARTITION BY canonical_facility_id ORDER BY period_date DESC) AS rn
            FROM ap_community360.fact_facility_service_rbk
        ),
        latest_ps_service AS (
            SELECT canonical_facility_id, footfall, utilization_index,
                   ROW_NUMBER() OVER (PARTITION BY canonical_facility_id ORDER BY period_date DESC) AS rn
            FROM ap_community360.fact_facility_service_police_station
        ),
        agg_access AS (
            SELECT canonical_facility_id, SUM(COALESCE(population_served, 0)) AS total_population_served
            FROM ap_community360.fact_facility_access
            GROUP BY canonical_facility_id
        ),
        agg_phc_access AS (
            SELECT canonical_facility_id, SUM(COALESCE(population_served, 0)) AS total_population_served
            FROM ap_community360.fact_facility_access_phc
            GROUP BY canonical_facility_id
        ),
        agg_rbk_access AS (
            SELECT canonical_facility_id, SUM(COALESCE(population_served, 0)) AS total_population_served
            FROM ap_community360.fact_facility_access_rbk
            GROUP BY canonical_facility_id
        ),
        agg_elec_access AS (
            SELECT canonical_facility_id, SUM(COALESCE(population_served, 0)) AS total_population_served
            FROM ap_community360.fact_facility_access_electricity_infra
            GROUP BY canonical_facility_id
        )
        SELECT
            f.canonical_facility_id,
            f.facility_name,
            f.facility_category,
            ft.type_code,
            ft.type_name,
            ft.sector,
            ft.governing_department,
            f.operational_status,
            f.verification_status,
            f.condition_grade,
            f.latitude,
            f.longitude,
            g.district_name,
            g.mandal_name,
            COALESCE(g.ulb_name, g.village_habitation, g.ward_name) AS city_town,
            f.pincode,
            ft.service_norm_radius_km,
            COALESCE(ls.footfall, lrbk.footfall, lps.footfall) AS footfall,
            COALESCE(ls.utilization_index, lrbk.utilization_index, lps.utilization_index) AS utilization_index,
            COALESCE(
                aa.total_population_served,
                aphc.total_population_served,
                arbk.total_population_served,
                aelec.total_population_served
            ) AS total_population_served
        FROM ap_community360.dim_facility f
        LEFT JOIN ap_community360.dim_facility_type ft ON f.facility_type_id = ft.facility_type_id
        LEFT JOIN ap_community360.dim_geography g ON f.geography_id = g.geography_id
        LEFT JOIN latest_service ls ON f.canonical_facility_id = ls.canonical_facility_id AND ls.rn = 1
        LEFT JOIN latest_rbk_service lrbk ON f.canonical_facility_id = lrbk.canonical_facility_id AND lrbk.rn = 1
        LEFT JOIN latest_ps_service lps ON f.canonical_facility_id = lps.canonical_facility_id AND lps.rn = 1
        LEFT JOIN agg_access aa ON f.canonical_facility_id = aa.canonical_facility_id
        LEFT JOIN agg_phc_access aphc ON f.canonical_facility_id = aphc.canonical_facility_id
        LEFT JOIN agg_rbk_access arbk ON f.canonical_facility_id = arbk.canonical_facility_id
        LEFT JOIN agg_elec_access aelec ON f.canonical_facility_id = aelec.canonical_facility_id
        WHERE {where_sql}
        ORDER BY {order_sql}
        {limit_sql}
        """

        pins: list[FacilityMapPin] = []
        with get_impala_connection(self.settings) as conn:
            cur = conn.cursor()
            cur.execute(sql, params)
            for row in cur.fetchall():
                lat, lon = row[10], row[11]
                pins.append(
                    FacilityMapPin(
                        canonical_facility_id=row[0],
                        facility_name=row[1] or row[0],
                        facility_category=row[2] or "OTHER",
                        type_code=row[3],
                        type_name=row[4],
                        sector=row[5],
                        governing_department=row[6],
                        operational_status=row[7],
                        verification_status=row[8],
                        condition_grade=row[9],
                        latitude=float(lat) if lat is not None else None,
                        longitude=float(lon) if lon is not None else None,
                        has_coordinates=(lat is not None and lon is not None),
                        district_name=row[12],
                        mandal_name=row[13],
                        city_town=row[14],
                        pincode=row[15],
                        service_norm_radius_km=float(row[16]) if row[16] is not None else None,
                        footfall=int(row[17]) if row[17] is not None else None,
                        utilization_index=float(row[18]) if row[18] is not None else None,
                        total_population_served=int(row[19]) if row[19] is not None else None,
                    )
                )

        return pins, len(pins)

    def get_facility(self, canonical_facility_id: str) -> Optional[FacilityDetail]:
        sql = """
        SELECT
            f.canonical_facility_id, f.facility_name, f.facility_category,
            ft.type_code, ft.type_name, ft.sector, ft.governing_department,
            f.operational_status, f.verification_status, f.condition_grade,
            f.latitude, f.longitude, g.district_name, g.mandal_name,
            COALESCE(g.ulb_name, g.village_habitation, g.ward_name) AS city_town,
            f.pincode, ft.service_norm_radius_km,
            f.managing_authority, f.ownership_type, f.address_line,
            f.geohash, f.h3_index, g.lgd_district_code, g.lgd_mandal_code, g.lgd_village_code
        FROM ap_community360.dim_facility f
        LEFT JOIN ap_community360.dim_facility_type ft ON f.facility_type_id = ft.facility_type_id
        LEFT JOIN ap_community360.dim_geography g ON f.geography_id = g.geography_id
        WHERE f.canonical_facility_id = %s AND f.is_current = TRUE
        LIMIT 1
        """
        with get_impala_connection(self.settings) as conn:
            cur = conn.cursor()
            cur.execute(sql, [canonical_facility_id])
            row = cur.fetchone()
            if not row:
                return None
            lat, lon = row[10], row[11]
            return FacilityDetail(
                canonical_facility_id=row[0],
                facility_name=row[1] or row[0],
                facility_category=row[2] or "OTHER",
                type_code=row[3],
                type_name=row[4],
                sector=row[5],
                governing_department=row[6],
                operational_status=row[7],
                verification_status=row[8],
                condition_grade=row[9],
                latitude=float(lat) if lat is not None else None,
                longitude=float(lon) if lon is not None else None,
                has_coordinates=(lat is not None and lon is not None),
                district_name=row[12],
                mandal_name=row[13],
                city_town=row[14],
                pincode=row[15],
                service_norm_radius_km=float(row[16]) if row[16] is not None else None,
                managing_authority=row[17],
                ownership_type=row[18],
                address_line=row[19],
                geohash=row[20],
                h3_index=row[21],
                lgd_district_code=row[22],
                lgd_mandal_code=row[23],
                lgd_village_code=row[24],
            )

    def get_filter_options(
        self,
        district: Optional[str] = None,
        mandal: Optional[str] = None,
        city: Optional[str] = None,
        category: Optional[str] = None,
    ) -> FilterOptionsResponse:
        sql = """
        SELECT
            g.district_name,
            g.mandal_name,
            COALESCE(g.ulb_name, g.village_habitation, g.ward_name) AS city_town,
            f.facility_category,
            f.operational_status,
            COUNT(*) AS cnt,
            AVG(f.latitude) AS avg_lat,
            AVG(f.longitude) AS avg_lon
        FROM ap_community360.dim_facility f
        LEFT JOIN ap_community360.dim_geography g ON f.geography_id = g.geography_id
        WHERE f.is_current = TRUE AND f.record_status = 'ACTIVE'
        GROUP BY 1, 2, 3, 4, 5
        """
        districts_set: set[str] = set(get_static_districts(self.settings.static_catalog_path))
        mandals_set: set[str] = set()
        cities_set: set[str] = set()
        categories_set: set[str] = set(get_static_categories(self.settings.static_catalog_path))
        statuses_set: set[str] = set()
        tree: dict[str, dict[str, dict[str, dict[str, int]]]] = defaultdict(
            lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(int)))
        )
        town_points: list[TownPoint] = []

        with get_impala_connection(self.settings) as conn:
            cur = conn.cursor()
            cur.execute(sql)
            for d_name, m_name, c_name, cat, st, cnt, avg_lat, avg_lon in cur.fetchall():
                if d_name:
                    districts_set.add(d_name.title())
                if m_name and (not district or (d_name or "").lower() == district.lower()):
                    mandals_set.add(m_name.title())
                if c_name and (not mandal or (m_name or "").lower() == mandal.lower()):
                    cities_set.add(c_name.title())
                if cat:
                    categories_set.add(cat)
                if st:
                    statuses_set.add(st)

                tree[d_name or "Unassigned"][m_name or "Unassigned"][c_name or "Unassigned"][cat or "OTHER"] += int(cnt)
                if c_name and d_name and avg_lat is not None and avg_lon is not None:
                    town_points.append(
                        TownPoint(
                            name=c_name,
                            district_name=d_name,
                            mandal_name=m_name,
                            latitude=float(avg_lat),
                            longitude=float(avg_lon),
                            facility_count=int(cnt),
                        )
                    )

        hierarchy: list[FilterHierarchyNode] = []
        for d_name in sorted(tree):
            m_nodes = []
            d_cnt = 0
            for m_name in sorted(tree[d_name]):
                c_nodes = []
                m_cnt = 0
                for c_name in sorted(tree[d_name][m_name]):
                    cat_nodes = [
                        FilterHierarchyNode(name=k, count=v)
                        for k, v in sorted(tree[d_name][m_name][c_name].items())
                    ]
                    c_cnt = sum(n.count for n in cat_nodes)
                    m_cnt += c_cnt
                    c_nodes.append(FilterHierarchyNode(name=c_name, count=c_cnt, children=cat_nodes))
                d_cnt += m_cnt
                m_nodes.append(FilterHierarchyNode(name=m_name, count=m_cnt, children=c_nodes))
            hierarchy.append(FilterHierarchyNode(name=d_name, count=d_cnt, children=m_nodes))

        return FilterOptionsResponse(
            districts=sorted(districts_set),
            mandals=sorted(mandals_set),
            cities=sorted(cities_set),
            categories=sorted(categories_set),
            statuses=sorted(statuses_set),
            hierarchy=hierarchy,
            category_hierarchy=get_static_category_hierarchy(self.settings.static_catalog_path),
            town_points=town_points,
        )

    def validate_fact_coverage(self) -> dict[str, Any]:
        """Validate row counts across generic and domain-specific fact tables in Impala."""
        results: dict[str, Any] = {}
        with get_impala_connection(self.settings) as conn:
            cur = conn.cursor()
            for tbl in DOMAIN_FACT_TABLES:
                try:
                    cur.execute(f"SELECT COUNT(*), COUNT(DISTINCT canonical_facility_id) FROM {tbl}")
                    row = cur.fetchone()
                    results[tbl] = {
                        "rows": int(row[0]) if row else 0,
                        "distinct_facilities": int(row[1]) if row else 0,
                        "status": "ok",
                    }
                except Exception as exc:
                    results[tbl] = {"status": "error", "detail": str(exc)}
        return results
