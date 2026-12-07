import { useCallback, useEffect, useMemo, useState } from "react";
import {
  fetchApMaskGeoJson,
  fetchDistrictGeoJson,
  fetchFacilities,
  fetchFacilityDetail,
  fetchFilterOptions,
  fetchMajorTowns,
  fetchMandalGeoJson,
  fetchStateGeoJson,
} from "./api/client";
import { FacilityDrawer } from "./components/FacilityDrawer";
import { FacilityMap } from "./components/FacilityMap";
import { FilterSidebar } from "./components/FilterSidebar";
import { HeaderBar } from "./components/HeaderBar";
import type {
  ActiveFilters,
  FacilityDetail,
  FacilityMapPin,
  FilterOptionsResponse,
  MajorTown,
} from "./types/facility";

const DEFAULT_FILTERS: ActiveFilters = {
  district: "",
  mandal: "",
  city: "",
  category: "",
  sub_type: "",
  status: "",
  search: "",
  mapped_only: false,
  verified_only: false,
  sort_by: "name",
};

export function App() {
  const [filters, setFilters] = useState<ActiveFilters>(DEFAULT_FILTERS);
  const [options, setOptions] = useState<FilterOptionsResponse | null>(null);
  const [facilities, setFacilities] = useState<FacilityMapPin[]>([]);
  const [total, setTotal] = useState(0);
  const [mappedCount, setMappedCount] = useState(0);
  const [dataSource, setDataSource] = useState("csv");
  const [refreshedAt, setRefreshedAt] = useState<string | null>(null);
  const [selectedFacility, setSelectedFacility] = useState<FacilityDetail | null>(null);
  const [stateGeoJson, setStateGeoJson] = useState<GeoJSON.FeatureCollection | null>(null);
  const [apMaskGeoJson, setApMaskGeoJson] = useState<GeoJSON.FeatureCollection | null>(null);
  const [districtGeoJson, setDistrictGeoJson] = useState<GeoJSON.FeatureCollection | null>(null);
  const [mandalGeoJson, setMandalGeoJson] = useState<GeoJSON.FeatureCollection | null>(null);
  const [majorTowns, setMajorTowns] = useState<MajorTown[]>([]);
  const [refreshIntervalSec, setRefreshIntervalSec] = useState(30);
  const [isLoading, setIsLoading] = useState(false);
  const [excludedIds, setExcludedIds] = useState<Set<string>>(() => new Set());

  const plottedFacilities = useMemo(
    () => facilities.filter((f) => !excludedIds.has(f.canonical_facility_id)),
    [facilities, excludedIds]
  );

  const loadData = useCallback(async () => {
    setIsLoading(true);
    try {
      const [facRes, optRes] = await Promise.all([
        fetchFacilities(filters),
        fetchFilterOptions(filters.district || undefined, filters.mandal || undefined),
      ]);
      setFacilities(facRes.items);
      setTotal(facRes.total);
      setMappedCount(facRes.mapped_count);
      setDataSource(facRes.data_source);
      setRefreshedAt(facRes.refreshed_at);
      setOptions(optRes);
    } catch (err) {
      console.error("Failed to refresh facility data:", err);
    } finally {
      setIsLoading(false);
    }
  }, [filters]);

  // Initial static geo boundaries & towns load
  useEffect(() => {
    fetchStateGeoJson().then(setStateGeoJson).catch(console.error);
    fetchApMaskGeoJson().then(setApMaskGeoJson).catch(console.error);
    fetchDistrictGeoJson().then(setDistrictGeoJson).catch(console.error);
    fetchMandalGeoJson().then(setMandalGeoJson).catch(console.error);
    fetchMajorTowns()
      .then((res) => setMajorTowns(res.items))
      .catch(console.error);
  }, []);

  // Load facilities whenever filters change
  useEffect(() => {
    loadData();
  }, [loadData]);

  // Frequent auto-refresh polling
  useEffect(() => {
    if (refreshIntervalSec <= 0) return;
    const timer = window.setInterval(loadData, refreshIntervalSec * 1000);
    return () => window.clearInterval(timer);
  }, [refreshIntervalSec, loadData]);

  const handleSelectFacility = useCallback(async (fac: FacilityMapPin) => {
    try {
      const detail = await fetchFacilityDetail(fac.canonical_facility_id);
      setSelectedFacility(detail);
    } catch {
      setSelectedFacility(fac);
    }
  }, []);

  const handleUpdateFilters = useCallback((patch: Partial<ActiveFilters>) => {
    if ("district" in patch || "mandal" in patch) {
      setSelectedFacility(null);
    }
    setFilters((prev) => ({ ...prev, ...patch }));
  }, []);

  const handleResetFilters = useCallback(() => {
    setFilters(DEFAULT_FILTERS);
    setExcludedIds(new Set());
    setSelectedFacility(null);
  }, []);

  const handleToggleIds = useCallback((ids: string[], checked: boolean) => {
    setExcludedIds((prev) => {
      const next = new Set(prev);
      if (checked) {
        ids.forEach((id) => next.delete(id));
      } else {
        ids.forEach((id) => next.add(id));
      }
      return next;
    });
  }, []);

  const handleSelectDistrictFromMap = useCallback((districtName: string) => {
    setFilters((prev) => ({
      ...prev,
      district: prev.district.toLowerCase() === districtName.toLowerCase() ? "" : districtName,
      mandal: "",
      city: "",
    }));
  }, []);

  return (
    <div className="app-shell">
      <HeaderBar
        total={plottedFacilities.length}
        mappedCount={plottedFacilities.filter((f) => f.has_coordinates).length}
        dataSource={dataSource}
        refreshedAt={refreshedAt}
        refreshIntervalSec={refreshIntervalSec}
        isLoading={isLoading}
        onChangeRefreshInterval={setRefreshIntervalSec}
        onManualRefresh={loadData}
      />

      <main className="main-workspace">
        <FilterSidebar
          filters={filters}
          options={options}
          facilities={facilities}
          excludedIds={excludedIds}
          selectedFacilityId={selectedFacility?.canonical_facility_id ?? null}
          onUpdateFilters={handleUpdateFilters}
          onResetFilters={handleResetFilters}
          onToggleIds={handleToggleIds}
          onSelectFacility={handleSelectFacility}
        />

        <div style={{ position: "relative", flex: 1, display: "flex", height: "100%", minWidth: 0, minHeight: 0 }}>
          <FacilityMap
            facilities={plottedFacilities}
            selectedFacility={selectedFacility}
            selectedDistrict={filters.district}
            selectedMandal={filters.mandal}
            stateGeoJson={stateGeoJson}
            apMaskGeoJson={apMaskGeoJson}
            districtGeoJson={districtGeoJson}
            mandalGeoJson={mandalGeoJson}
            majorTowns={majorTowns}
            townPoints={options?.town_points ?? []}
            onSelectFacility={handleSelectFacility}
            onSelectDistrict={handleSelectDistrictFromMap}
            onSelectMandal={(mandalName, districtName) =>
              setFilters((prev) => ({
                ...prev,
                district: districtName || prev.district,
                mandal: prev.mandal.toLowerCase() === mandalName.toLowerCase() ? "" : mandalName,
                city: "",
              }))
            }
          />

          {selectedFacility && (
            <FacilityDrawer
              facility={selectedFacility}
              onClose={() => setSelectedFacility(null)}
            />
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
