"""GeoJSON boundary endpoints for Andhra Pradesh State, Districts, and Towns."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from app.config import Settings, get_settings

router = APIRouter(prefix="/api/v1/geo", tags=["geo"])

# Major Andhra Pradesh cities & towns with exact coordinates (open-source reference)
AP_MAJOR_TOWNS: list[dict[str, Any]] = [
    {"name": "Visakhapatnam", "district": "Visakhapatnam", "lat": 17.6868, "lon": 83.2185, "tier": "Metro"},
    {"name": "Vijayawada", "district": "Ntr", "lat": 16.5062, "lon": 80.6480, "tier": "Metro"},
    {"name": "Guntur", "district": "Guntur", "lat": 16.3067, "lon": 80.4365, "tier": "City"},
    {"name": "Tirupati", "district": "Tirupati", "lat": 13.6288, "lon": 79.4192, "tier": "City"},
    {"name": "Kurnool", "district": "Kurnool", "lat": 15.8281, "lon": 78.0373, "tier": "City"},
    {"name": "Nellore", "district": "Sri Potti Sriramulu Nellore", "lat": 14.4426, "lon": 79.9865, "tier": "City"},
    {"name": "Rajahmundry", "district": "East Godavari", "lat": 17.0005, "lon": 81.8040, "tier": "City"},
    {"name": "Kakinada", "district": "Kakinada", "lat": 16.9891, "lon": 82.2475, "tier": "City"},
    {"name": "Kadapa", "district": "Ysr", "lat": 14.4673, "lon": 78.8242, "tier": "City"},
    {"name": "Anantapur", "district": "Ananthapuramu", "lat": 14.6819, "lon": 77.6006, "tier": "City"},
    {"name": "Eluru", "district": "Eluru", "lat": 16.7107, "lon": 81.0952, "tier": "City"},
    {"name": "Ongole", "district": "Prakasam", "lat": 15.5057, "lon": 80.0499, "tier": "City"},
    {"name": "Vizianagaram", "district": "Vizianagaram", "lat": 18.1067, "lon": 83.3956, "tier": "City"},
    {"name": "Srikakulam", "district": "Srikakulam", "lat": 18.2949, "lon": 83.8938, "tier": "Town"},
    {"name": "Machilipatnam", "district": "Krishna", "lat": 16.1875, "lon": 81.1389, "tier": "Town"},
    {"name": "Chittoor", "district": "Chittoor", "lat": 13.2172, "lon": 79.1003, "tier": "Town"},
    {"name": "Amaravati", "district": "Guntur", "lat": 16.5131, "lon": 80.5165, "tier": "Capital"},
    {"name": "Bhimavaram", "district": "West Godavari", "lat": 16.5449, "lon": 81.5212, "tier": "Town"},
    {"name": "Nandyal", "district": "Nandyal", "lat": 15.4786, "lon": 78.4836, "tier": "Town"},
    {"name": "Parvathipuram", "district": "Parvathipuram Manyam", "lat": 18.7833, "lon": 83.4256, "tier": "Town"},
]


@router.get("/state")
def get_state_boundary(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    path = settings.boundaries_dir / "ap_state.geojson"
    if not path.exists():
        raise HTTPException(status_code=404, detail="State boundary GeoJSON not found")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/mask")
def get_ap_mask(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    path = settings.boundaries_dir / "ap_mask.geojson"
    if not path.exists():
        raise HTTPException(status_code=404, detail="AP mask GeoJSON not found")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/districts")
def get_district_boundaries(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    path = settings.boundaries_dir / "ap_districts.geojson"
    if not path.exists():
        raise HTTPException(status_code=404, detail="District boundaries GeoJSON not found")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/mandals")
def get_mandal_boundaries(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    light_path = settings.boundaries_dir / "ap_mandals_light.geojson"
    path = light_path if light_path.exists() else settings.boundaries_dir / "ap_mandals.geojson"
    if not path.exists():
        return {"type": "FeatureCollection", "features": []}
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/towns")
def get_major_towns() -> dict[str, Any]:
    return {"items": AP_MAJOR_TOWNS}
