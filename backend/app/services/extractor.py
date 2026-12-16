"""Static category/sub-type/district extractor for Impala (Kerberos) and CSV."""

from __future__ import annotations

import csv
import json
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.auth.kerberos import get_impala_connection
from app.config import Settings
from app.repositories.static_catalog import load_static_catalog

EXTRACT_Q3_SQL = """
SELECT
    UPPER(TRIM(f.facility_category))            AS category_key,
    f.facility_category                         AS category,
    ft.type_code,
    UPPER(TRIM(ft.type_name))                   AS sub_type_key,
    ft.type_name                                AS sub_type,
    ft.sector,
    ft.governing_department,
    ft.service_norm_radius_km,
    g.district_name,
    COUNT(DISTINCT f.canonical_facility_id)     AS facility_id_count
FROM ap_community360.dim_facility f
LEFT JOIN ap_community360.dim_geography g
       ON f.geography_id = g.geography_id
LEFT JOIN ap_community360.dim_facility_type ft
       ON f.facility_type_id = ft.facility_type_id
WHERE f.is_current = TRUE
  AND f.record_status = 'ACTIVE'
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9
ORDER BY 1, 4, 9
"""


def _clean(val: Any) -> str | None:
    if val is None:
        return None
    s = str(val).strip()
    return None if not s or s.upper() == "NULL" else s


def _rows_to_catalog(rows: list[dict[str, Any]], source_label: str) -> dict[str, Any]:
    """Aggregate flat Q3-style rows into category_types_static.json structure."""
    cat_map: dict[str, dict[str, Any]] = {}
    districts_set: set[str] = set()

    for r in rows:
        cat_key = _clean(r.get("category_key")) or "OTHER"
        cat_name = _clean(r.get("category")) or cat_key
        sub_key = _clean(r.get("sub_type_key")) or "GENERAL"
        sub_name = _clean(r.get("sub_type")) or sub_key
        type_code = _clean(r.get("type_code"))
        sector = _clean(r.get("sector"))
        dept = _clean(r.get("governing_department"))
        norm_raw = r.get("service_norm_radius_km")
        norm_km = float(norm_raw) if norm_raw not in (None, "", "NULL") else None
        dist_name = _clean(r.get("district_name"))
        cnt = int(r.get("facility_id_count") or 0)

        if cat_key not in cat_map:
            cat_map[cat_key] = {
                "category_key": cat_key,
                "category": cat_name,
                "sub_types": {},
            }

        sub_dict = cat_map[cat_key]["sub_types"]
        if sub_key not in sub_dict:
            sub_dict[sub_key] = {
                "type_code": type_code,
                "sub_type_key": sub_key,
                "sub_type": sub_name,
                "sector": sector,
                "governing_department": dept,
                "service_norm_radius_km": norm_km,
                "facility_id_count": 0,
                "districts": defaultdict(int),
            }

        sub_dict[sub_key]["facility_id_count"] += cnt
        if dist_name:
            districts_set.add(dist_name)
            sub_dict[sub_key]["districts"][dist_name] += cnt

    categories_list: list[dict[str, Any]] = []
    total_sub_types = 0

    for cat_key in sorted(cat_map):
        cat_entry = cat_map[cat_key]
        sub_list: list[dict[str, Any]] = []
        cat_dists: set[str] = set()
        cat_total = 0

        for sub_key in sorted(cat_entry["sub_types"]):
            sub = cat_entry["sub_types"][sub_key]
            dists_sorted = [
                {"name": d, "count": c} for d, c in sorted(sub["districts"].items())
            ]
            cat_dists.update(sub["districts"].keys())
            cat_total += sub["facility_id_count"]
            sub_list.append(
                {
                    "type_code": sub["type_code"],
                    "sub_type_key": sub["sub_type_key"],
                    "sub_type": sub["sub_type"],
                    "sector": sub["sector"],
                    "governing_department": sub["governing_department"],
                    "service_norm_radius_km": sub["service_norm_radius_km"],
                    "facility_id_count": sub["facility_id_count"],
                    "district_count": len(dists_sorted),
                    "districts": dists_sorted,
                }
            )

        total_sub_types += len(sub_list)
        categories_list.append(
            {
                "category_key": cat_entry["category_key"],
                "category": cat_entry["category"],
                "sub_types": sub_list,
                "sub_type_count": len(sub_list),
                "facility_id_count": cat_total,
                "district_count": len(cat_dists),
            }
        )

    return {
        "source": source_label,
        "extracted_at": datetime.now(timezone.utc).isoformat(),
        "category_count": len(categories_list),
        "sub_type_count": total_sub_types,
        "categories": categories_list,
        "districts": sorted(districts_set),
    }


def _extract_from_impala(settings: Settings) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with get_impala_connection(settings) as conn:
        cur = conn.cursor()
        cur.execute(EXTRACT_Q3_SQL)
        for r in cur.fetchall():
            rows.append(
                {
                    "category_key": r[0],
                    "category": r[1],
                    "type_code": r[2],
                    "sub_type_key": r[3],
                    "sub_type": r[4],
                    "sector": r[5],
                    "governing_department": r[6],
                    "service_norm_radius_km": r[7],
                    "district_name": r[8],
                    "facility_id_count": r[9],
                }
            )
    return rows


def _extract_from_csv(csv_path: Path) -> list[dict[str, Any]]:
    if not csv_path.is_file():
        return []
    grouped: dict[tuple[str, ...], int] = defaultdict(int)
    with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        for row in csv.DictReader(f):
            cat = _clean(row.get("facility_category")) or "OTHER"
            sub = _clean(row.get("type_name")) or _clean(row.get("subtype_classification")) or "General"
            type_code = _clean(row.get("type_code")) or ""
            sector = _clean(row.get("sector")) or ""
            dept = _clean(row.get("governing_department")) or ""
            norm = _clean(row.get("service_norm_radius_km")) or ""
            dist = _clean(row.get("district_name")) or ""
            key = (cat.upper(), cat, type_code, sub.upper(), sub, sector, dept, norm, dist.upper() if dist else "")
            grouped[key] += 1

    return [
        {
            "category_key": k[0],
            "category": k[1],
            "type_code": k[2] or None,
            "sub_type_key": k[3],
            "sub_type": k[4],
            "sector": k[5] or None,
            "governing_department": k[6] or None,
            "service_norm_radius_km": k[7] or None,
            "district_name": k[8] or None,
            "facility_id_count": cnt,
        }
        for k, cnt in grouped.items()
    ]


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(path)


def _atomic_write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".csv.tmp")
    fieldnames = [
        "category_key",
        "category",
        "type_code",
        "sub_type_key",
        "sub_type",
        "sector",
        "governing_department",
        "service_norm_radius_km",
        "district_name",
        "facility_id_count",
    ]
    with tmp.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k) for k in fieldnames})
    tmp.replace(path)


def run_static_extraction(settings: Settings, write_files: bool = True) -> dict[str, Any]:
    """Extract category/sub-type/district data, update static JSON/CSV, and report stats."""
    t0 = time.perf_counter()

    if settings.data_source == "impala":
        raw_rows = _extract_from_impala(settings)
        source_label = "impala:extract_category_types.sql"
    else:
        raw_rows = _extract_from_csv(settings.sample_csv_path)
        source_label = f"csv:{settings.sample_csv_path.name}"

    catalog = _rows_to_catalog(raw_rows, source_label)
    json_path = settings.static_catalog_path
    csv_path = json_path.with_suffix(".csv")

    if write_files and raw_rows:
        _atomic_write_json(json_path, catalog)
        _atomic_write_csv(csv_path, raw_rows)
        load_static_catalog.cache_clear()

    duration_ms = round((time.perf_counter() - t0) * 1000, 2)
    total_facilities = sum(c["facility_id_count"] for c in catalog["categories"])

    return {
        "status": "ok",
        "data_source": settings.data_source,
        "source_label": source_label,
        "files_updated": bool(write_files and raw_rows),
        "json_output_path": str(json_path),
        "csv_output_path": str(csv_path),
        "raw_grouped_rows_extracted": len(raw_rows),
        "category_count": catalog["category_count"],
        "sub_type_count": catalog["sub_type_count"],
        "district_count": len(catalog["districts"]),
        "total_facility_count": total_facilities,
        "duration_ms": duration_ms,
        "extracted_at": catalog["extracted_at"],
        "categories_summary": [
            {
                "category": c["category"],
                "sub_type_count": c["sub_type_count"],
                "facility_id_count": c["facility_id_count"],
                "district_count": c["district_count"],
            }
            for c in catalog["categories"]
        ],
    }
