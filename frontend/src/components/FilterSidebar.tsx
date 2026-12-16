import { useEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, ChevronRight, FolderTree, ListFilter, Search } from "lucide-react";
import type {
  ActiveFilters,
  FacilityMapPin,
  FilterOptionsResponse,
} from "../types/facility";
import { getCategoryColor } from "../utils/categoryColors";

interface FilterSidebarProps {
  filters: ActiveFilters;
  options: FilterOptionsResponse | null;
  facilities: FacilityMapPin[];
  excludedIds: Set<string>;
  selectedFacilityId: string | null;
  onUpdateFilters: (patch: Partial<ActiveFilters>) => void;
  onResetFilters: () => void;
  onToggleIds: (ids: string[], checked: boolean) => void;
  onSelectFacility: (facility: FacilityMapPin) => void;
}

function TriCheckbox({
  checked,
  indeterminate,
  onChange,
}: {
  checked: boolean;
  indeterminate: boolean;
  onChange: (checked: boolean) => void;
}) {
  const ref = useRef<HTMLInputElement | null>(null);
  useEffect(() => {
    if (ref.current) {
      ref.current.indeterminate = indeterminate;
    }
  }, [indeterminate]);

  return (
    <input
      ref={ref}
      type="checkbox"
      checked={checked}
      onChange={(e) => onChange(e.target.checked)}
      onClick={(e) => e.stopPropagation()}
      style={{ cursor: "pointer", accentColor: "#0b2545" }}
    />
  );
}

export function FilterSidebar({
  filters,
  options,
  facilities,
  excludedIds,
  selectedFacilityId,
  onUpdateFilters,
  onResetFilters,
  onToggleIds,
  onSelectFacility,
}: FilterSidebarProps) {
  const [activeTab, setActiveTab] = useState<"tree" | "list">("tree");
  const [expanded, setExpanded] = useState<Record<string, boolean>>({});

  const toggleNode = (key: string) => {
    setExpanded((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  // Merge static 23-category catalog with live facilities
  const groupedTree = useMemo(() => {
    const map = new Map<string, Map<string, { items: FacilityMapPin[]; staticCount: number }>>();

    // Seed from static category_hierarchy so all 23 categories & 24 sub-types appear automatically
    (options?.category_hierarchy ?? []).forEach((catNode) => {
      if (!map.has(catNode.name)) map.set(catNode.name, new Map());
      const subMap = map.get(catNode.name)!;
      catNode.children.forEach((subNode) => {
        if (!subMap.has(subNode.name)) {
          subMap.set(subNode.name, { items: [], staticCount: subNode.count });
        }
      });
    });

    facilities.forEach((f) => {
      const cat = f.facility_category || "OTHER";
      const sub = f.type_name || f.subtype_classification || "General";
      if (!map.has(cat)) map.set(cat, new Map());
      const subMap = map.get(cat)!;
      if (!subMap.has(sub)) subMap.set(sub, { items: [], staticCount: 0 });
      subMap.get(sub)!.items.push(f);
    });

    return Array.from(map.entries())
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([cat, subMap]) => {
        const subCategories = Array.from(subMap.entries())
          .sort(([a], [b]) => a.localeCompare(b))
          .map(([subName, entry]) => ({
            name: subName,
            items: entry.items,
            staticCount: entry.staticCount,
            ids: entry.items.map((i) => i.canonical_facility_id),
          }));
        const allIds = subCategories.flatMap((s) => s.ids);
        const totalStatic = subCategories.reduce((acc, s) => acc + s.staticCount, 0);
        return {
          name: cat,
          subCategories,
          staticCount: totalStatic,
          ids: allIds,
        };
      });
  }, [facilities, options]);

  const allFacilityIds = useMemo(
    () => facilities.map((f) => f.canonical_facility_id),
    [facilities]
  );
  const selectedAllCount = allFacilityIds.filter((id) => !excludedIds.has(id)).length;
  const allChecked = allFacilityIds.length > 0 && selectedAllCount === allFacilityIds.length;
  const allIndeterminate = selectedAllCount > 0 && selectedAllCount < allFacilityIds.length;

  return (
    <aside className="sidebar-30">
      <div className="sidebar-controls">
        <div className="search-box">
          <Search size={14} />
          <input
            type="text"
            className="search-input"
            placeholder="Search facility, ID, district, mandal..."
            value={filters.search}
            onChange={(e) => onUpdateFilters({ search: e.target.value })}
          />
        </div>

        <div className="control-row">
          <select
            className="filter-select"
            value={filters.district}
            onChange={(e) =>
              onUpdateFilters({ district: e.target.value, mandal: "", city: "" })
            }
          >
            <option value="">All Districts</option>
            {options?.districts.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>

          <select
            className="filter-select"
            value={filters.mandal}
            onChange={(e) => onUpdateFilters({ mandal: e.target.value, city: "" })}
            disabled={!options?.mandals.length}
          >
            <option value="">All Mandals</option>
            {options?.mandals.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
        </div>

        <div className="control-row">
          <select
            className="filter-select"
            value={filters.sort_by}
            onChange={(e) =>
              onUpdateFilters({
                sort_by: e.target.value as ActiveFilters["sort_by"],
              })
            }
          >
            <option value="name">Sort: Name</option>
            <option value="utilization">Sort: Utilization</option>
            <option value="population">Sort: Pop. Served</option>
          </select>

          <button
            type="button"
            className={`filter-chip ${filters.mapped_only ? "active" : ""}`}
            onClick={() => onUpdateFilters({ mapped_only: !filters.mapped_only })}
          >
            GPS Only
          </button>

          <button
            type="button"
            className={`filter-chip ${filters.verified_only ? "active" : ""}`}
            onClick={() => onUpdateFilters({ verified_only: !filters.verified_only })}
          >
            Verified
          </button>

          <button type="button" className="btn-clear" onClick={onResetFilters}>
            Reset
          </button>
        </div>
      </div>

      <div className="sidebar-tabs">
        <button
          type="button"
          className={`tab-btn ${activeTab === "tree" ? "active" : ""}`}
          onClick={() => setActiveTab("tree")}
        >
          <FolderTree size={13} style={{ marginRight: 5, verticalAlign: -2 }} />
          Categories ({selectedAllCount}/{allFacilityIds.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === "list" ? "active" : ""}`}
          onClick={() => setActiveTab("list")}
        >
          <ListFilter size={13} style={{ marginRight: 5, verticalAlign: -2 }} />
          Facility List ({selectedAllCount})
        </button>
      </div>

      <div className="sidebar-scroll">
        {activeTab === "tree" ? (
          <div>
            {/* Master Select All / Deselect All */}
            <div
              className="tree-row"
              style={{
                borderBottom: "1px solid var(--border-color)",
                marginBottom: 6,
                paddingBottom: 7,
                fontWeight: 600,
              }}
              onClick={() => onToggleIds(allFacilityIds, !allChecked)}
            >
              <div className="tree-left">
                <TriCheckbox
                  checked={allChecked}
                  indeterminate={allIndeterminate}
                  onChange={(checked) => onToggleIds(allFacilityIds, checked)}
                />
                <span className="tree-label">All Categories &amp; Facilities</span>
              </div>
              <span className="tree-count">
                {selectedAllCount}/{allFacilityIds.length}
              </span>
            </div>

            {groupedTree.map((cat) => {
              const catKey = `cat::${cat.name}`;
              const isCatExpanded = !!expanded[catKey];
              const catSelectedCount = cat.ids.filter((id) => !excludedIds.has(id)).length;
              const catChecked = cat.ids.length > 0 && catSelectedCount === cat.ids.length;
              const catIndeterminate =
                catSelectedCount > 0 && catSelectedCount < cat.ids.length;

              return (
                <div key={catKey} className="tree-node">
                  <div
                    className={`tree-row ${catChecked || catIndeterminate ? "selected" : ""}`}
                    onClick={() => toggleNode(catKey)}
                    title={cat.name}
                  >
                    <div className="tree-left">
                      {isCatExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                      <TriCheckbox
                        checked={catChecked}
                        indeterminate={catIndeterminate}
                        onChange={(checked) => onToggleIds(cat.ids, checked)}
                      />
                      <span
                        className="legend-dot"
                        style={{ backgroundColor: getCategoryColor(cat.name) }}
                      />
                      <span className="tree-label">{cat.name.replace(/_/g, " ")}</span>
                    </div>
                    <span className="tree-count">
                      {catSelectedCount}/{cat.ids.length}
                    </span>
                  </div>

                  {isCatExpanded && (
                    <div className="tree-children">
                      {cat.subCategories.map((sub) => {
                        const subKey = `${catKey}::${sub.name}`;
                        const isSubExpanded = !!expanded[subKey];
                        const subSelectedCount = sub.ids.filter(
                          (id) => !excludedIds.has(id)
                        ).length;
                        const subChecked =
                          sub.ids.length > 0 && subSelectedCount === sub.ids.length;
                        const subIndeterminate =
                          subSelectedCount > 0 && subSelectedCount < sub.ids.length;

                        return (
                          <div key={subKey} className="tree-node">
                            <div
                              className={`tree-row ${
                                subChecked || subIndeterminate ? "selected" : ""
                              }`}
                              onClick={() => toggleNode(subKey)}
                              title={sub.name}
                            >
                              <div className="tree-left">
                                {isSubExpanded ? (
                                  <ChevronDown size={13} />
                                ) : (
                                  <ChevronRight size={13} />
                                )}
                                <TriCheckbox
                                  checked={subChecked}
                                  indeterminate={subIndeterminate}
                                  onChange={(checked) => onToggleIds(sub.ids, checked)}
                                />
                                <span className="tree-label">{sub.name}</span>
                              </div>
                              <span className="tree-count">
                                {subSelectedCount}/{sub.ids.length}
                              </span>
                            </div>

                            {isSubExpanded && (
                              <div className="tree-children">
                                {sub.items.map((fac) => {
                                  const isFacChecked = !excludedIds.has(
                                    fac.canonical_facility_id
                                  );
                                  return (
                                    <div
                                      key={fac.canonical_facility_id}
                                      className={`tree-row ${
                                        selectedFacilityId === fac.canonical_facility_id
                                          ? "selected"
                                          : ""
                                      }`}
                                      onClick={() => onSelectFacility(fac)}
                                    >
                                      <div className="tree-left">
                                        <input
                                          type="checkbox"
                                          checked={isFacChecked}
                                          onChange={(e) =>
                                            onToggleIds(
                                              [fac.canonical_facility_id],
                                              e.target.checked
                                            )
                                          }
                                          onClick={(e) => e.stopPropagation()}
                                          style={{ cursor: "pointer", accentColor: "#0b2545" }}
                                        />
                                        <span className="tree-label">{fac.facility_name}</span>
                                      </div>
                                      {!fac.has_coordinates && (
                                        <span className="no-gps-badge">No GPS</span>
                                      )}
                                    </div>
                                  );
                                })}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        ) : (
          facilities
            .filter((fac) => !excludedIds.has(fac.canonical_facility_id))
            .map((fac) => (
              <div
                key={fac.canonical_facility_id}
                className={`facility-card ${
                  selectedFacilityId === fac.canonical_facility_id ? "selected" : ""
                }`}
                onClick={() => onSelectFacility(fac)}
              >
                <div className="facility-card-top">
                  <div className="facility-title">{fac.facility_name}</div>
                  <span
                    className="cat-badge"
                    style={{ backgroundColor: getCategoryColor(fac.facility_category) }}
                  >
                    {fac.facility_category}
                  </span>
                </div>
                <div className="facility-meta">
                  <span>{fac.district_name || "Unknown District"}</span>
                  {fac.mandal_name && <span>• {fac.mandal_name}</span>}
                  {fac.city_town && <span>• {fac.city_town}</span>}
                  {!fac.has_coordinates && <span className="no-gps-badge">No GPS</span>}
                </div>
              </div>
            ))
        )}
      </div>
    </aside>
  );
}
