import type { FacilityDetail } from "../types/facility";
import { getCategoryColor } from "../utils/categoryColors";

interface FacilityDrawerProps {
  facility: FacilityDetail;
  onClose: () => void;
}

export function FacilityDrawer({ facility, onClose }: FacilityDrawerProps) {
  return (
    <div className="detail-drawer">
      <div className="drawer-header">
        <div>
          <span
            className="cat-badge"
            style={{ backgroundColor: getCategoryColor(facility.facility_category) }}
          >
            {facility.facility_category}
          </span>
          <h3 style={{ margin: "6px 0 2px", fontSize: 15, color: "var(--ap-navy-dark)" }}>
            {facility.facility_name}
          </h3>
          <div style={{ fontSize: 11.5, color: "var(--text-muted)" }}>
            ID: {facility.canonical_facility_id}
          </div>
        </div>
        <button type="button" className="drawer-close" onClick={onClose} title="Close">
          ×
        </button>
      </div>

      <div className="detail-grid">
        <div className="detail-kv">
          <div className="detail-kv-label">District</div>
          <div className="detail-kv-val">{facility.district_name || "—"}</div>
        </div>
        <div className="detail-kv">
          <div className="detail-kv-label">Mandal / Area</div>
          <div className="detail-kv-val">
            {facility.mandal_name || facility.city_town || "—"}
          </div>
        </div>
        <div className="detail-kv">
          <div className="detail-kv-label">Department</div>
          <div className="detail-kv-val">{facility.governing_department || "—"}</div>
        </div>
        <div className="detail-kv">
          <div className="detail-kv-label">Status</div>
          <div className="detail-kv-val">
            {facility.operational_status || "—"} ({facility.verification_status || "—"})
          </div>
        </div>
        <div className="detail-kv">
          <div className="detail-kv-label">Coordinates</div>
          <div className="detail-kv-val">
            {facility.has_coordinates
              ? `${facility.latitude?.toFixed(5)}, ${facility.longitude?.toFixed(5)}`
              : "No GPS"}
          </div>
        </div>
        <div className="detail-kv">
          <div className="detail-kv-label">Service Norm Radius</div>
          <div className="detail-kv-val">
            {facility.service_norm_radius_km != null
              ? `${facility.service_norm_radius_km} km`
              : "—"}
          </div>
        </div>
        <div className="detail-kv">
          <div className="detail-kv-label">District Population</div>
          <div className="detail-kv-val">
            {facility.district_population != null
              ? facility.district_population.toLocaleString()
              : "—"}
          </div>
        </div>
        <div className="detail-kv">
          <div className="detail-kv-label">Utilization / Footfall</div>
          <div className="detail-kv-val">
            {facility.utilization_index != null
              ? `${(facility.utilization_index * 100).toFixed(1)}%`
              : facility.footfall != null
              ? facility.footfall.toLocaleString()
              : "—"}
          </div>
        </div>
      </div>

      {facility.address_line && (
        <div className="detail-kv" style={{ marginTop: 8 }}>
          <div className="detail-kv-label">Address</div>
          <div className="detail-kv-val">{facility.address_line}</div>
        </div>
      )}
    </div>
  );
}
