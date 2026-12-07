import { MapPin, RefreshCw } from "lucide-react";

interface HeaderBarProps {
  total: number;
  mappedCount: number;
  dataSource: string;
  refreshedAt: string | null;
  refreshIntervalSec: number;
  isLoading: boolean;
  onChangeRefreshInterval: (sec: number) => void;
  onManualRefresh: () => void;
}

export function HeaderBar({
  total,
  mappedCount,
  dataSource,
  refreshedAt,
  refreshIntervalSec,
  isLoading,
  onChangeRefreshInterval,
  onManualRefresh,
}: HeaderBarProps) {
  const formattedTime = refreshedAt
    ? new Date(refreshedAt).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })
    : "—";

  return (
    <header className="top-header">
      <div className="header-brand">
        <div className="brand-badge">
          <MapPin size={18} />
        </div>
        <div>
          <div className="brand-title">AP Community 360 — State Facility Map</div>
          <div className="brand-subtitle">
            Andhra Pradesh Geo-Intelligence &amp; Infrastructure Explorer
          </div>
        </div>
      </div>

      <div className="header-metrics">
        <div className="kpi-pill">
          <span>Facilities:</span>
          <strong>{total}</strong>
        </div>
        <div className="kpi-pill">
          <span>GPS Mapped:</span>
          <strong>{mappedCount}</strong>
        </div>
        <div className="kpi-pill">
          <span className="status-dot" />
          <span>{dataSource === "impala" ? "Impala GSSAPI" : "Sample CSV"}</span>
        </div>

        <div className="sync-controls">
          <select
            className="select-compact"
            value={refreshIntervalSec}
            onChange={(e) => onChangeRefreshInterval(Number(e.target.value))}
            title="Auto-refresh interval"
          >
            <option value={15}>Auto: 15s</option>
            <option value={30}>Auto: 30s</option>
            <option value={60}>Auto: 60s</option>
            <option value={0}>Manual</option>
          </select>

          <button
            type="button"
            className="btn-refresh"
            onClick={onManualRefresh}
            disabled={isLoading}
            title={`Last updated: ${formattedTime}`}
          >
            <RefreshCw size={13} className={isLoading ? "spin" : ""} />
            <span>{formattedTime}</span>
          </button>
        </div>
      </div>
    </header>
  );
}
