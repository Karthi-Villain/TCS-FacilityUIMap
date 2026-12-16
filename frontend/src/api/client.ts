import type {
  ActiveFilters,
  FacilityDetail,
  FacilityListResponse,
  FilterOptionsResponse,
  MajorTown,
} from "../types/facility";

const apiPrefix = (import.meta.env.VITE_API_BASE_URL || "").trim().replace(/\/+$/, "");
const API_BASE = `${apiPrefix}/api/v1`;

export async function fetchFacilities(filters: ActiveFilters): Promise<FacilityListResponse> {
  const params = new URLSearchParams();
  if (filters.district) params.set("district", filters.district);
  if (filters.mandal) params.set("mandal", filters.mandal);
  if (filters.city) params.set("city", filters.city);
  if (filters.category) params.set("category", filters.category);
  if (filters.sub_type) params.set("sub_type", filters.sub_type);
  if (filters.status) params.set("status", filters.status);
  if (filters.search) params.set("search", filters.search);
  if (filters.mapped_only) params.set("mapped_only", "true");
  if (filters.verified_only) params.set("verified_only", "true");
  params.set("sort_by", filters.sort_by);

  const res = await fetch(`${API_BASE}/facilities?${params.toString()}`);
  if (!res.ok) throw new Error(`Failed to fetch facilities (${res.status})`);
  return res.json();
}

export async function fetchFilterOptions(
  district?: string,
  mandal?: string
): Promise<FilterOptionsResponse> {
  const params = new URLSearchParams();
  if (district) params.set("district", district);
  if (mandal) params.set("mandal", mandal);
  const res = await fetch(`${API_BASE}/filters?${params.toString()}`);
  if (!res.ok) throw new Error(`Failed to fetch filter options (${res.status})`);
  return res.json();
}

export async function fetchFacilityDetail(canonicalId: string): Promise<FacilityDetail> {
  const res = await fetch(`${API_BASE}/facilities/${encodeURIComponent(canonicalId)}`);
  if (!res.ok) throw new Error(`Failed to fetch facility detail (${res.status})`);
  return res.json();
}

export async function fetchStateGeoJson(): Promise<GeoJSON.FeatureCollection> {
  const res = await fetch(`${API_BASE}/geo/state`);
  if (!res.ok) throw new Error(`Failed to load state boundary (${res.status})`);
  return res.json();
}

export async function fetchApMaskGeoJson(): Promise<GeoJSON.FeatureCollection> {
  const res = await fetch(`${API_BASE}/geo/mask`);
  if (!res.ok) throw new Error(`Failed to load AP mask (${res.status})`);
  return res.json();
}

export async function fetchDistrictGeoJson(): Promise<GeoJSON.FeatureCollection> {
  const res = await fetch(`${API_BASE}/geo/districts`);
  if (!res.ok) throw new Error(`Failed to load district boundaries (${res.status})`);
  return res.json();
}

export async function fetchMandalGeoJson(): Promise<GeoJSON.FeatureCollection> {
  const res = await fetch(`${API_BASE}/geo/mandals`);
  if (!res.ok) throw new Error(`Failed to load mandal boundaries (${res.status})`);
  return res.json();
}

export async function fetchMajorTowns(): Promise<{ items: MajorTown[] }> {
  const res = await fetch(`${API_BASE}/geo/towns`);
  if (!res.ok) throw new Error(`Failed to load major towns (${res.status})`);
  return res.json();
}
