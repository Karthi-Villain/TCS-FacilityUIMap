export interface FacilityMapPin {
  canonical_facility_id: string;
  facility_name: string;
  facility_category: string;
  type_code?: string | null;
  type_name?: string | null;
  sector?: string | null;
  governing_department?: string | null;
  operational_status?: string | null;
  verification_status?: string | null;
  condition_grade?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  has_coordinates: boolean;
  district_name?: string | null;
  mandal_name?: string | null;
  city_town?: string | null;
  pincode?: string | null;
  service_norm_radius_km?: number | null;
  footfall?: number | null;
  utilization_index?: number | null;
  total_population_served?: number | null;
  subtype_classification?: string | null;
}

export interface FacilityDetail extends FacilityMapPin {
  managing_authority?: string | null;
  ownership_type?: string | null;
  address_line?: string | null;
  geohash?: string | null;
  h3_index?: string | null;
  lgd_district_code?: string | null;
  lgd_mandal_code?: string | null;
  lgd_village_code?: string | null;
  latest_service_period?: string | null;
  beneficiaries_served?: number | null;
  avg_distance_km?: number | null;
  avg_travel_time_min?: number | null;
  total_households_served?: number | null;
  district_population?: number | null;
  district_households?: number | null;
  district_urbanization_pct?: number | null;
}

export interface FacilityListResponse {
  total: number;
  mapped_count: number;
  data_source: string;
  refreshed_at: string;
  items: FacilityMapPin[];
}

export interface FilterHierarchyNode {
  name: string;
  count: number;
  children: FilterHierarchyNode[];
}

export interface TownPoint {
  name: string;
  district_name: string;
  mandal_name?: string | null;
  latitude: number;
  longitude: number;
  facility_count: number;
}

export interface FilterOptionsResponse {
  districts: string[];
  mandals: string[];
  cities: string[];
  categories: string[];
  statuses: string[];
  hierarchy: FilterHierarchyNode[];
  category_hierarchy: FilterHierarchyNode[];
  town_points: TownPoint[];
}

export interface MajorTown {
  name: string;
  district: string;
  lat: number;
  lon: number;
  tier: string;
}

export interface ActiveFilters {
  district: string;
  mandal: string;
  city: string;
  category: string;
  sub_type: string;
  status: string;
  search: string;
  mapped_only: boolean;
  verified_only: boolean;
  sort_by: "name" | "utilization" | "population";
}
