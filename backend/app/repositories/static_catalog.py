"""Static category/sub-type/district catalog loader from extract_category_types.sql output."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.schemas.facility import FilterHierarchyNode


@lru_cache
def load_static_catalog(catalog_path: Path) -> dict[str, Any]:
    if not catalog_path.is_file():
        return {"category_count": 0, "sub_type_count": 0, "categories": [], "districts": []}
    with catalog_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def get_static_categories(catalog_path: Path) -> list[str]:
    data = load_static_catalog(catalog_path)
    return sorted({c["category"] for c in data.get("categories", []) if c.get("category")})


def get_static_districts(catalog_path: Path) -> list[str]:
    data = load_static_catalog(catalog_path)
    return [d.title() for d in data.get("districts", []) if d]


def get_static_category_hierarchy(catalog_path: Path) -> list[FilterHierarchyNode]:
    data = load_static_catalog(catalog_path)
    nodes: list[FilterHierarchyNode] = []
    for cat in data.get("categories", []):
        sub_nodes = [
            FilterHierarchyNode(
                name=sub.get("sub_type") or sub.get("sub_type_key") or "General",
                count=int(sub.get("facility_id_count") or 0),
            )
            for sub in cat.get("sub_types", [])
        ]
        nodes.append(
            FilterHierarchyNode(
                name=cat["category"],
                count=int(cat.get("facility_id_count") or sum(s.count for s in sub_nodes)),
                children=sub_nodes,
            )
        )
    return nodes
