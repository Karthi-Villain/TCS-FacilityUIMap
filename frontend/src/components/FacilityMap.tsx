import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { ChevronDown, ChevronUp, Layers } from "lucide-react";
import type { FacilityDetail, FacilityMapPin, MajorTown, TownPoint } from "../types/facility";
import { CATEGORY_COLORS, getCategoryColor } from "../utils/categoryColors";

interface FacilityMapProps {
  facilities: FacilityMapPin[];
  selectedFacility: FacilityDetail | null;
  selectedDistrict: string;
  selectedMandal: string;
  stateGeoJson: GeoJSON.FeatureCollection | null;
  apMaskGeoJson: GeoJSON.FeatureCollection | null;
  districtGeoJson: GeoJSON.FeatureCollection | null;
  mandalGeoJson: GeoJSON.FeatureCollection | null;
  majorTowns: MajorTown[];
  townPoints: TownPoint[];
  onSelectFacility: (facility: FacilityMapPin) => void;
  onSelectDistrict: (districtName: string) => void;
  onSelectMandal: (mandalName: string, districtName?: string) => void;
}

const AP_CENTER: [number, number] = [15.9129, 79.74];
const AP_BOUNDS = L.latLngBounds([12.2, 76.2], [19.5, 85.3]);

function featureIntersectsBounds(feature: GeoJSON.Feature, bounds: L.LatLngBounds): boolean {
  try {
    const layerBounds = L.geoJSON(feature).getBounds();
    return layerBounds.isValid() && bounds.intersects(layerBounds);
  } catch {
    return true;
  }
}

export function FacilityMap({
  facilities,
  selectedFacility,
  selectedDistrict,
  selectedMandal,
  stateGeoJson,
  apMaskGeoJson,
  districtGeoJson,
  mandalGeoJson,
  majorTowns,
  townPoints,
  onSelectFacility,
  onSelectDistrict,
  onSelectMandal,
}: FacilityMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);

  const osmLayerRef = useRef<L.TileLayer | null>(null);
  const maskLayerRef = useRef<L.GeoJSON | null>(null);
  const districtLayerRef = useRef<L.GeoJSON | null>(null);
  const mandalLayerRef = useRef<L.GeoJSON | null>(null);
  const stateLayerRef = useRef<L.GeoJSON | null>(null);
  const radiusLayerRef = useRef<L.LayerGroup | null>(null);
  const townLayerRef = useRef<L.LayerGroup | null>(null);
  const markerLayerRef = useRef<L.LayerGroup | null>(null);

  const initialFitDoneRef = useRef(false);
  const [zoomLevel, setZoomLevel] = useState(7);
  const [viewBounds, setViewBounds] = useState<L.LatLngBounds | null>(null);

  // Menu closed by default
  const [panelOpen, setPanelOpen] = useState(false);

  // AP Boundaries & Data toggles
  const [dimOutsideAp, setDimOutsideAp] = useState(true);
  const [autoZoomDetails, setAutoZoomDetails] = useState(true);
  const [showStateBorder, setShowStateBorder] = useState(true);
  const [showDistrictBorders, setShowDistrictBorders] = useState(true);
  const [showMandalBorders, setShowMandalBorders] = useState(true);
  const [showTowns, setShowTowns] = useState(true);
  const [showFacilities, setShowFacilities] = useState(true);
  const [showRadius, setShowRadius] = useState(true);

  // Default map mode from frontend env (VITE_DEFAULT_MAP_MODE="canvas" or "osm")
  const envDefaultMode =
    (import.meta.env.VITE_DEFAULT_MAP_MODE || "osm").trim().toLowerCase() === "canvas"
      ? "canvas"
      : "osm";
  const [mapMode, setMapMode] = useState<"osm" | "canvas">(envDefaultMode);
  const showOsmBase = mapMode === "osm";

  const onSelectFacilityRef = useRef(onSelectFacility);
  onSelectFacilityRef.current = onSelectFacility;
  const onSelectDistrictRef = useRef(onSelectDistrict);
  onSelectDistrictRef.current = onSelectDistrict;
  const onSelectMandalRef = useRef(onSelectMandal);
  onSelectMandalRef.current = onSelectMandal;

  // Initialize Leaflet Map once (Canvas renderer)
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: AP_CENTER,
      zoom: 7,
      minZoom: 6,
      maxZoom: 18,
      maxBounds: AP_BOUNDS,
      maxBoundsViscosity: 0.5,
      preferCanvas: true,
      attributionControl: false,
    });

    map.createPane("apMaskPane").style.zIndex = "350";
    map.createPane("districtsPane").style.zIndex = "410";
    map.createPane("mandalsPane").style.zIndex = "420";
    map.createPane("statePane").style.zIndex = "430";

    osmLayerRef.current = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
    });
    if (envDefaultMode === "osm") {
      osmLayerRef.current.addTo(map);
    }

    maskLayerRef.current = L.geoJSON(undefined, { pane: "apMaskPane" }).addTo(map);
    districtLayerRef.current = L.geoJSON(undefined, { pane: "districtsPane" }).addTo(map);
    mandalLayerRef.current = L.geoJSON(undefined, { pane: "mandalsPane" }).addTo(map);
    stateLayerRef.current = L.geoJSON(undefined, { pane: "statePane" }).addTo(map);
    radiusLayerRef.current = L.layerGroup().addTo(map);
    townLayerRef.current = L.layerGroup().addTo(map);
    markerLayerRef.current = L.layerGroup().addTo(map);

    const syncViewport = () => {
      setZoomLevel(Math.round(map.getZoom()));
      setViewBounds(map.getBounds());
    };
    map.on("zoomend", syncViewport);
    map.on("moveend", syncViewport);
    setViewBounds(map.getBounds());

    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [envDefaultMode]);

  // Toggle OpenStreetMap Base vs Pure Canvas Mode on the spot
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !osmLayerRef.current) return;

    if (showOsmBase && !map.hasLayer(osmLayerRef.current)) {
      osmLayerRef.current.addTo(map);
    } else if (!showOsmBase && map.hasLayer(osmLayerRef.current)) {
      map.removeLayer(osmLayerRef.current);
    }
  }, [showOsmBase]);

  // Render Semi-Transparent Outside-AP Mask
  useEffect(() => {
    const layer = maskLayerRef.current;
    if (!layer) return;
    layer.clearLayers();
    if (!dimOutsideAp || !apMaskGeoJson) return;

    L.geoJSON(apMaskGeoJson, {
      pane: "apMaskPane",
      interactive: false,
      style: {
        color: "transparent",
        weight: 0,
        fillColor: showOsmBase ? "#e2e8f0" : "#cbd5e1",
        fillOpacity: showOsmBase ? 0.52 : 0.35,
      },
    }).addTo(layer);
  }, [apMaskGeoJson, dimOutsideAp, showOsmBase]);

  // Render AP State Border + Complete Fit on Initial Opening
  useEffect(() => {
    const map = mapRef.current;
    const layer = stateLayerRef.current;
    if (!map || !layer) return;
    layer.clearLayers();
    if (!stateGeoJson) return;

    if (showStateBorder) {
      const stateGeo = L.geoJSON(stateGeoJson, {
        pane: "statePane",
        interactive: false,
        style: {
          color: "#0b2545",
          weight: 3,
          opacity: 1,
          fillOpacity: 0,
        },
      }).addTo(layer);

      if (!initialFitDoneRef.current && stateGeo.getBounds().isValid()) {
        initialFitDoneRef.current = true;
        map.fitBounds(stateGeo.getBounds(), { padding: [20, 20], animate: false });
      }
    }
  }, [stateGeoJson, showStateBorder]);

  // Render 26 AP District Borders + District Name Labels
  useEffect(() => {
    const map = mapRef.current;
    const layer = districtLayerRef.current;
    if (!map || !layer) return;
    layer.clearLayers();
    if (!showDistrictBorders || !districtGeoJson) return;

    const selectedLower = selectedDistrict.trim().toLowerCase();
    const showDistrictLabels = !showOsmBase || zoomLevel < 9;

    const geo = L.geoJSON(districtGeoJson, {
      pane: "districtsPane",
      style: (feature) => {
        const name = String(feature?.properties?.district || "").toLowerCase();
        const isMatch = !!selectedLower && name === selectedLower;
        return {
          color: isMatch ? "#d97706" : showOsmBase ? "#1e3a8a" : "#475569",
          weight: isMatch ? 2.8 : 1.5,
          opacity: 0.95,
          fillColor: isMatch ? "#f59e0b" : showOsmBase ? "#1e3a8a" : "#ffffff",
          fillOpacity: isMatch ? 0.2 : showOsmBase ? 0.04 : 0.88,
        };
      },
      onEachFeature: (feature, featureLayer) => {
        const dName = String(feature?.properties?.district || "District");
        if (showDistrictLabels) {
          featureLayer.bindTooltip(dName, {
            permanent: true,
            direction: "center",
            className: "district-label-tooltip",
          });
        } else {
          featureLayer.bindTooltip(`District: ${dName}`, { sticky: true });
        }
        featureLayer.on("click", () => {
          onSelectDistrictRef.current(dName);
        });
      },
    });

    geo.addTo(layer);

    if (!initialFitDoneRef.current && geo.getBounds().isValid()) {
      initialFitDoneRef.current = true;
      map.fitBounds(geo.getBounds(), { padding: [20, 20], animate: false });
    }
  }, [districtGeoJson, showDistrictBorders, selectedDistrict, showOsmBase, zoomLevel]);

  // Zoom-wise & Viewport-aware Mandal Loading (selected district OR surrounding mandals in viewport)
  const mandalsVisibleNow =
    showMandalBorders && (!autoZoomDetails || zoomLevel >= 8 || !!selectedDistrict || !!selectedMandal);

  useEffect(() => {
    const layer = mandalLayerRef.current;
    if (!layer) return;
    layer.clearLayers();
    if (!mandalsVisibleNow || !mandalGeoJson) return;

    const selectedLower = selectedMandal.trim().toLowerCase();
    const distLower = selectedDistrict.trim().toLowerCase();
    const paddedBounds = viewBounds ? viewBounds.pad(0.2) : null;
    const showMandalLabels = zoomLevel >= 9;

    const visibleFeatures = mandalGeoJson.features.filter((f) => {
      if (zoomLevel < 8.5 && distLower) {
        return String(f.properties?.dtname || "").trim().toLowerCase() === distLower;
      }
      if (paddedBounds) {
        return featureIntersectsBounds(f, paddedBounds);
      }
      return true;
    });

    L.geoJSON(
      { type: "FeatureCollection", features: visibleFeatures } as GeoJSON.FeatureCollection,
      {
        pane: "mandalsPane",
        style: (feature) => {
          const name = String(feature?.properties?.sdtname || "").toLowerCase();
          const isMatch = !!selectedLower && name === selectedLower;
          return {
            color: isMatch ? "#b45309" : "#475569",
            weight: isMatch ? 2.4 : 0.85,
            opacity: isMatch ? 1 : 0.7,
            fillColor: isMatch ? "#f59e0b" : "transparent",
            fillOpacity: isMatch ? 0.22 : 0,
          };
        },
        onEachFeature: (feature, featureLayer) => {
          const mName = feature?.properties?.sdtname;
          const dName = feature?.properties?.dtname;
          if (mName) {
            if (showMandalLabels) {
              featureLayer.bindTooltip(String(mName), {
                permanent: true,
                direction: "center",
                className: "mandal-label-tooltip",
              });
            } else {
              featureLayer.bindTooltip(`Mandal: ${mName}${dName ? ` (${dName})` : ""}`, {
                sticky: true,
              });
            }
            featureLayer.on("click", () => {
              onSelectMandalRef.current(String(mName), dName ? String(dName) : undefined);
            });
          }
        },
      }
    ).addTo(layer);
  }, [mandalGeoJson, mandalsVisibleNow, selectedMandal, selectedDistrict, zoomLevel, viewBounds]);

  // Zoom-wise Cities, Towns & Villages
  useEffect(() => {
    const layer = townLayerRef.current;
    if (!layer) return;
    layer.clearLayers();
    if (!showTowns) return;

    const seen = new Set<string>();
    majorTowns.forEach((t) => {
      const isTopTier = t.tier === "Capital" || t.tier === "Metro";
      if (autoZoomDetails && zoomLevel < 8 && !isTopTier) return;

      seen.add(t.name.toLowerCase());
      const marker = L.circleMarker([t.lat, t.lon], {
        radius: isTopTier ? 5 : 3.5,
        color: "#0b2545",
        weight: 1.5,
        fillColor: "#f59e0b",
        fillOpacity: 0.95,
      });
      marker.bindTooltip(`${t.name} (${t.lat.toFixed(3)}, ${t.lon.toFixed(3)})`, {
        permanent: isTopTier || (autoZoomDetails ? zoomLevel >= 9 : false),
        direction: "top",
        className: "town-label-tooltip",
      });
      marker.addTo(layer);
    });

    if (!autoZoomDetails || zoomLevel >= 10) {
      townPoints.forEach((tp) => {
        if (seen.has(tp.name.toLowerCase())) return;
        const marker = L.circleMarker([tp.latitude, tp.longitude], {
          radius: 3.5,
          color: "#1e3a8a",
          weight: 1.2,
          fillColor: "#ffffff",
          fillOpacity: 0.95,
        });
        marker.bindTooltip(
          `${tp.name} (${tp.latitude.toFixed(4)}, ${tp.longitude.toFixed(4)})`,
          {
            permanent: zoomLevel >= 11,
            direction: "top",
            className: "town-label-tooltip",
          }
        );
        marker.addTo(layer);
      });
    }
  }, [majorTowns, townPoints, showTowns, autoZoomDetails, zoomLevel]);

  // Render Facility Markers
  useEffect(() => {
    const layer = markerLayerRef.current;
    if (!layer) return;
    layer.clearLayers();
    if (!showFacilities) return;

    facilities.forEach((fac) => {
      if (!fac.has_coordinates || fac.latitude == null || fac.longitude == null) return;
      const isSelected = selectedFacility?.canonical_facility_id === fac.canonical_facility_id;
      const color = getCategoryColor(fac.facility_category);

      const marker = L.circleMarker([fac.latitude, fac.longitude], {
        radius: isSelected ? 10 : 7,
        color: isSelected ? "#0b2545" : "#ffffff",
        weight: isSelected ? 3 : 1.8,
        fillColor: color,
        fillOpacity: 0.95,
      });

      marker.bindTooltip(
        `<strong>${fac.facility_name}</strong><br/>${fac.facility_category} • ${
          fac.district_name || ""
        }<br/>Lat: ${fac.latitude.toFixed(5)}, Lon: ${fac.longitude.toFixed(5)}`
      );

      marker.on("click", () => {
        onSelectFacilityRef.current(fac);
      });

      marker.addTo(layer);
    });
  }, [facilities, selectedFacility, showFacilities]);

  const prevCameraKeyRef = useRef<string>("||");

  // Service Norm Radius circle (never moves camera)
  useEffect(() => {
    const radiusLayer = radiusLayerRef.current;
    if (!radiusLayer) return;
    radiusLayer.clearLayers();

    if (
      showRadius &&
      selectedFacility &&
      selectedFacility.has_coordinates &&
      selectedFacility.latitude != null &&
      selectedFacility.longitude != null &&
      selectedFacility.service_norm_radius_km
    ) {
      L.circle([selectedFacility.latitude, selectedFacility.longitude], {
        radius: selectedFacility.service_norm_radius_km * 1000,
        color: "#d97706",
        weight: 2.2,
        dashArray: "5 5",
        fillColor: "#f59e0b",
        fillOpacity: 0.14,
      }).addTo(radiusLayer);
    }
  }, [selectedFacility, showRadius]);

  // Single deterministic camera controller
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;

    const cameraKey = `${selectedFacility?.canonical_facility_id || ""}|${selectedDistrict}|${selectedMandal}`;
    if (cameraKey === prevCameraKeyRef.current) return;
    prevCameraKeyRef.current = cameraKey;

    map.stop();

    if (
      selectedFacility &&
      selectedFacility.has_coordinates &&
      selectedFacility.latitude != null &&
      selectedFacility.longitude != null
    ) {
      map.flyTo(
        [selectedFacility.latitude, selectedFacility.longitude],
        Math.max(map.getZoom(), 12),
        { duration: 0.55 }
      );
      return;
    }

    if (selectedMandal && mandalLayerRef.current) {
      const mLower = selectedMandal.trim().toLowerCase();
      let matchedBounds: L.LatLngBounds | null = null;
      mandalLayerRef.current.eachLayer((group) => {
        if ("eachLayer" in group) {
          (group as L.GeoJSON).eachLayer((l) => {
            const feat = (l as L.GeoJSON & { feature?: GeoJSON.Feature }).feature;
            if (
              String(feat?.properties?.sdtname || "").trim().toLowerCase() === mLower &&
              "getBounds" in l
            ) {
              matchedBounds = (l as L.Polygon).getBounds();
            }
          });
        }
      });
      if (matchedBounds) {
        map.fitBounds(matchedBounds, { padding: [36, 36], maxZoom: 12, animate: true });
        return;
      }
    }

    if (selectedDistrict && districtLayerRef.current) {
      const dLower = selectedDistrict.trim().toLowerCase();
      let matchedBounds: L.LatLngBounds | null = null;
      districtLayerRef.current.eachLayer((group) => {
        if ("eachLayer" in group) {
          (group as L.GeoJSON).eachLayer((l) => {
            const feat = (l as L.GeoJSON & { feature?: GeoJSON.Feature }).feature;
            if (
              String(feat?.properties?.district || "").trim().toLowerCase() === dLower &&
              "getBounds" in l
            ) {
              matchedBounds = (l as L.Polygon).getBounds();
            }
          });
        }
      });
      if (matchedBounds) {
        map.fitBounds(matchedBounds, { padding: [36, 36], maxZoom: 10, animate: true });
        return;
      }
    }

    // "All Districts" / Reset -> fit complete AP State
    if (stateLayerRef.current && stateLayerRef.current.getBounds().isValid()) {
      map.fitBounds(stateLayerRef.current.getBounds(), { padding: [20, 20], animate: true });
    } else {
      map.setView(AP_CENTER, 7, { animate: true });
    }
  }, [selectedFacility, selectedDistrict, selectedMandal]);

  const zoomStageLabel =
    zoomLevel < 8
      ? `State View (Zoom ${zoomLevel}) • Click or zoom for Mandals`
      : zoomLevel < 10
      ? `District View (Zoom ${zoomLevel}) • Mandals & Towns Visible`
      : `Local View (Zoom ${zoomLevel}) • Villages & Habitations Visible`;

  return (
    <section className="map-70">
      <div
        ref={containerRef}
        style={{
          width: "100%",
          height: "100%",
          background: showOsmBase ? "#f8fafc" : "#e2e8f0",
        }}
      />

      <div
        style={{
          position: "absolute",
          top: 14,
          left: "50%",
          transform: "translateX(-50%)",
          zIndex: 480,
          background: "rgba(11, 37, 69, 0.9)",
          color: "#fff",
          padding: "5px 12px",
          borderRadius: 999,
          fontSize: 11.5,
          fontWeight: 600,
          boxShadow: "0 2px 8px rgba(15,23,42,0.22)",
          pointerEvents: "none",
          whiteSpace: "nowrap",
        }}
      >
        {zoomStageLabel}
      </div>

      {/* On-the-spot Map Mode Switcher */}
      <div
        style={{
          position: "absolute",
          top: 14,
          right: panelOpen ? 268 : 162,
          zIndex: 490,
          display: "flex",
          background: "rgba(255,255,255,0.96)",
          border: "1px solid var(--border-color)",
          borderRadius: 8,
          overflow: "hidden",
          boxShadow: "0 2px 8px var(--shadow-color)",
        }}
      >
        <button
          type="button"
          onClick={() => setMapMode("osm")}
          style={{
            border: "none",
            padding: "6px 10px",
            fontSize: 11.5,
            fontWeight: 600,
            cursor: "pointer",
            background: mapMode === "osm" ? "var(--ap-navy-dark)" : "transparent",
            color: mapMode === "osm" ? "#fff" : "var(--text-color)",
          }}
        >
          OpenStreetMap
        </button>
        <button
          type="button"
          onClick={() => setMapMode("canvas")}
          style={{
            border: "none",
            padding: "6px 10px",
            fontSize: 11.5,
            fontWeight: 600,
            cursor: "pointer",
            background: mapMode === "canvas" ? "var(--ap-navy-dark)" : "transparent",
            color: mapMode === "canvas" ? "#fff" : "var(--text-color)",
          }}
        >
          Canvas (No OSM)
        </button>
      </div>

      <div
        className="map-overlay-controls"
        style={{
          width: panelOpen ? 245 : "auto",
          minWidth: panelOpen ? 245 : 140,
          maxHeight: "calc(100vh - 120px)",
          overflowY: "auto",
        }}
      >
        <div className="overlay-header" onClick={() => setPanelOpen((p) => !p)}>
          <div className="overlay-title" style={{ display: "flex", alignItems: "center", gap: 6 }}>
            <Layers size={13} />
            <span>Map Layers</span>
          </div>
          {panelOpen ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
        </div>

        {panelOpen && (
          <>
            <div className="overlay-section-label">AP Boundaries &amp; Data</div>

            <label className="layer-toggle">
              <input
                type="checkbox"
                checked={autoZoomDetails}
                onChange={(e) => setAutoZoomDetails(e.target.checked)}
              />
              <span>Auto-Detail by Zoom</span>
            </label>

            <label className="layer-toggle">
              <input
                type="checkbox"
                checked={dimOutsideAp}
                onChange={(e) => setDimOutsideAp(e.target.checked)}
              />
              <span>Dim Outside AP States</span>
            </label>

            <label className="layer-toggle">
              <input
                type="checkbox"
                checked={showStateBorder}
                onChange={(e) => setShowStateBorder(e.target.checked)}
              />
              <span>AP State Border</span>
            </label>

            <label className="layer-toggle">
              <input
                type="checkbox"
                checked={showDistrictBorders}
                onChange={(e) => setShowDistrictBorders(e.target.checked)}
              />
              <span>District Borders (26)</span>
            </label>

            <label className="layer-toggle">
              <input
                type="checkbox"
                checked={showMandalBorders}
                onChange={(e) => setShowMandalBorders(e.target.checked)}
              />
              <span>Mandal Borders (670)</span>
            </label>

            <label className="layer-toggle">
              <input
                type="checkbox"
                checked={showTowns}
                onChange={(e) => setShowTowns(e.target.checked)}
              />
              <span>Cities, Towns &amp; Villages</span>
            </label>

            <label className="layer-toggle">
              <input
                type="checkbox"
                checked={showFacilities}
                onChange={(e) => setShowFacilities(e.target.checked)}
              />
              <span>Facilities</span>
            </label>

            <label className="layer-toggle">
              <input
                type="checkbox"
                checked={showRadius}
                onChange={(e) => setShowRadius(e.target.checked)}
              />
              <span>Service Norm Radius</span>
            </label>

            <div className="overlay-section-label">Map Base Mode</div>

            <div className="overlay-actions">
              <button
                type="button"
                className="overlay-mini-btn"
                style={{
                  background: mapMode === "osm" ? "var(--ap-navy-dark)" : undefined,
                  color: mapMode === "osm" ? "#fff" : undefined,
                }}
                onClick={() => setMapMode("osm")}
              >
                OpenStreetMap
              </button>
              <button
                type="button"
                className="overlay-mini-btn"
                style={{
                  background: mapMode === "canvas" ? "var(--ap-navy-dark)" : undefined,
                  color: mapMode === "canvas" ? "#fff" : undefined,
                }}
                onClick={() => setMapMode("canvas")}
              >
                Canvas (No OSM)
              </button>
            </div>
          </>
        )}
      </div>

      <div className="map-legend">
        <div className="overlay-title">Facility Categories</div>
        <div className="legend-grid">
          {Object.entries(CATEGORY_COLORS)
            .slice(0, 8)
            .map(([cat, color]) => (
              <div key={cat} className="legend-item">
                <span className="legend-dot" style={{ backgroundColor: color }} />
                <span>{cat.replace(/_/g, " ")}</span>
              </div>
            ))}
        </div>
      </div>
    </section>
  );
}
