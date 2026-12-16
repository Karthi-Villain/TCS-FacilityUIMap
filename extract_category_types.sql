-- =============================================================================
-- Facility Category / Sub-type Extraction Queries
-- Source schema : ap_community360
-- Tables        : dim_facility (f), dim_facility_type (ft), dim_geography (g)
--
-- Run against Impala (or any engine over the same tables). All queries filter to
-- live, active records only (is_current = TRUE AND record_status = 'ACTIVE').
-- =============================================================================

-- Q1. All UNIQUE (facility_category, type_name) pairs across the state.
SELECT DISTINCT
    UPPER(TRIM(f.facility_category))            AS category_key,
    f.facility_category                         AS category,
    ft.type_code,
    UPPER(TRIM(ft.type_name))                   AS sub_type_key,
    ft.type_name                                AS sub_type,
    ft.sector,
    ft.governing_department,
    ft.service_norm_radius_km
FROM ap_community360.dim_facility f
LEFT JOIN ap_community360.dim_facility_type ft
       ON f.facility_type_id = ft.facility_type_id
WHERE f.is_current = TRUE
  AND f.record_status = 'ACTIVE'
ORDER BY 1, 4;

-- Q2. UNIQUE (facility id, district, category, type_name)
SELECT DISTINCT
    f.canonical_facility_id,
    g.district_name,
    UPPER(TRIM(f.facility_category))            AS category_key,
    f.facility_category,
    ft.type_code,
    UPPER(TRIM(ft.type_name))                   AS sub_type_key,
    ft.type_name                                AS sub_type
FROM ap_community360.dim_facility f
LEFT JOIN ap_community360.dim_geography g
       ON f.geography_id = g.geography_id
LEFT JOIN ap_community360.dim_facility_type ft
       ON f.facility_type_id = ft.facility_type_id
WHERE f.is_current = TRUE
  AND f.record_status = 'ACTIVE'
ORDER BY g.district_name, 1;

-- Q3. Single flat static reference table (category -> sub-type -> district -> counts)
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
GROUP BY
    1, 2, 3, 4, 5, 6, 7, 8, 9
ORDER BY 1, 4, 9;

-- Q4. Compact key -> info lookup (aggregated across districts)
SELECT
    UPPER(TRIM(f.facility_category))            AS category_key,
    f.facility_category                         AS category,
    ft.type_code,
    UPPER(TRIM(ft.type_name))                   AS sub_type_key,
    ft.type_name                                AS sub_type,
    ft.sector,
    ft.governing_department,
    ft.service_norm_radius_km,
    COUNT(DISTINCT f.canonical_facility_id)     AS facility_id_count,
    COUNT(DISTINCT g.district_name)             AS district_count
FROM ap_community360.dim_facility f
LEFT JOIN ap_community360.dim_geography g
       ON f.geography_id = g.geography_id
LEFT JOIN ap_community360.dim_facility_type ft
       ON f.facility_type_id = ft.facility_type_id
WHERE f.is_current = TRUE
  AND f.record_status = 'ACTIVE'
GROUP BY
    1, 2, 3, 4, 5, 6, 7, 8
ORDER BY 1, 4;
