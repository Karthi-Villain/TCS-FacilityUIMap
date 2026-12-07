-- ============================================================================
-- AP Community 360 & Citizen 360 — Facility Map UI Sample Extraction Script
-- Compatible with: Apache Hive (Beeline / HiveServer2) & Apache Impala
-- Purpose: Extract 70 non-null sample facility rows for Facility Map UI:
--   * 40 rows: Complete end-to-end relations (Facility + Type + Geography +
--              Service Fact + Access Fact + Citizen360 District Context)
--   * 30 rows: Random non-null sample across data models (valid coordinates,
--              district, mandal, category, and operational status)
-- ============================================================================

-- Optional: If running in Hive to export directly to local CSV, uncomment below:
-- INSERT OVERWRITE LOCAL DIRECTORY '/tmp/facility_map_sample_50'
-- ROW FORMAT DELIMITED
-- FIELDS TERMINATED BY ','
-- STORED AS TEXTFILE

WITH latest_service AS (
    SELECT
        canonical_facility_id,
        period_date,
        period_grain,
        footfall,
        beneficiaries_served,
        throughput_units,
        occupancy_pct,
        utilization_index,
        ROW_NUMBER() OVER (
            PARTITION BY canonical_facility_id
            ORDER BY period_date DESC
        ) AS rn
    FROM ap_community360.fact_facility_service
),
agg_access AS (
    SELECT
        canonical_facility_id,
        COUNT(DISTINCT geography_id) AS catchments_served_count,
        ROUND(AVG(distance_km), 3) AS avg_distance_km,
        ROUND(AVG(travel_time_min), 2) AS avg_travel_time_min,
        SUM(COALESCE(population_served, 0)) AS total_population_served,
        SUM(COALESCE(households_served, 0)) AS total_households_served,
        MAX(CASE WHEN within_norm_distance = TRUE THEN 1 ELSE 0 END) AS has_within_norm_catchment
    FROM ap_community360.fact_facility_access
    GROUP BY canonical_facility_id
),
citizen_district AS (
    SELECT
        UPPER(TRIM(district_name)) AS district_key,
        district_id AS citizen_district_id,
        population AS district_population,
        households AS district_households,
        literacy_rate AS district_literacy_rate,
        urbanization_pct AS district_urbanization_pct
    FROM ap_citizen360.dim_district
    WHERE is_current = TRUE
),
complete_relations_40 AS (
    SELECT
        'COMPLETE_RELATIONS_40' AS sample_group,
        f.canonical_facility_id,
        f.facility_name,
        f.facility_short_name,
        f.facility_category,
        ft.type_code,
        ft.type_name,
        ft.sector,
        ft.governing_department,
        ft.service_norm_radius_km,
        f.ownership_type,
        f.managing_authority,
        f.operational_status,
        f.verification_status,
        f.condition_grade,
        f.construction_year,
        f.latitude,
        f.longitude,
        f.geohash,
        f.h3_index,
        f.pincode,
        f.address_line,
        -- Shared Conformed Geography
        g.geography_id,
        g.geo_level,
        g.state_name,
        g.district_name,
        g.mandal_name,
        g.gram_panchayat,
        g.ward_name,
        g.village_habitation,
        g.ulb_name,
        g.lgd_district_code,
        g.lgd_mandal_code,
        g.lgd_village_code,
        g.population AS geo_population,
        g.households AS geo_households,
        -- Service Utilisation Metrics (Latest Period)
        ls.period_date AS latest_service_period,
        ls.footfall,
        ls.beneficiaries_served,
        ls.throughput_units,
        ls.occupancy_pct,
        ls.utilization_index,
        -- Catchment & Access Metrics
        aa.catchments_served_count,
        aa.avg_distance_km,
        aa.avg_travel_time_min,
        aa.total_population_served,
        aa.total_households_served,
        aa.has_within_norm_catchment,
        -- Subtype Highlights (1:1 enrichments where applicable)
        COALESCE(
            sch.school_category,
            hosp.facility_level,
            phc.phc_type,
            awc.center_type,
            fps.fps_type,
            ps.police_station_type,
            park.park_type,
            cc.center_type,
            'GENERAL'
        ) AS subtype_classification,
        -- Citizen 360 District Context
        cd.citizen_district_id,
        cd.district_population,
        cd.district_households,
        cd.district_literacy_rate,
        cd.district_urbanization_pct
    FROM ap_community360.dim_facility f
    INNER JOIN ap_community360.dim_facility_type ft
        ON f.facility_type_id = ft.facility_type_id
    INNER JOIN ap_community360.dim_geography g
        ON f.geography_id = g.geography_id
    INNER JOIN latest_service ls
        ON f.canonical_facility_id = ls.canonical_facility_id
        AND ls.rn = 1
    INNER JOIN agg_access aa
        ON f.canonical_facility_id = aa.canonical_facility_id
    INNER JOIN citizen_district cd
        ON UPPER(TRIM(g.district_name)) = cd.district_key
    LEFT JOIN ap_community360.dim_facility_school sch
        ON f.canonical_facility_id = sch.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_hospital hosp
        ON f.canonical_facility_id = hosp.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_phc phc
        ON f.canonical_facility_id = phc.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_anganwadi awc
        ON f.canonical_facility_id = awc.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_fps fps
        ON f.canonical_facility_id = fps.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_police_station ps
        ON f.canonical_facility_id = ps.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_park park
        ON f.canonical_facility_id = park.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_community_center cc
        ON f.canonical_facility_id = cc.canonical_facility_id
    WHERE f.is_current = TRUE
      AND f.record_status = 'ACTIVE'
      AND f.facility_name IS NOT NULL
      AND f.facility_category IS NOT NULL
      AND f.operational_status IS NOT NULL
      AND f.latitude IS NOT NULL
      AND f.longitude IS NOT NULL
      AND g.district_name IS NOT NULL
      AND g.mandal_name IS NOT NULL
      AND ls.footfall IS NOT NULL
      AND aa.total_population_served IS NOT NULL
    ORDER BY f.canonical_facility_id
    LIMIT 40
),
random_model_30 AS (
    SELECT
        'RANDOM_MODEL_30' AS sample_group,
        f.canonical_facility_id,
        f.facility_name,
        f.facility_short_name,
        f.facility_category,
        ft.type_code,
        ft.type_name,
        ft.sector,
        ft.governing_department,
        ft.service_norm_radius_km,
        f.ownership_type,
        f.managing_authority,
        f.operational_status,
        f.verification_status,
        f.condition_grade,
        f.construction_year,
        f.latitude,
        f.longitude,
        f.geohash,
        f.h3_index,
        f.pincode,
        f.address_line,
        g.geography_id,
        g.geo_level,
        g.state_name,
        g.district_name,
        g.mandal_name,
        g.gram_panchayat,
        g.ward_name,
        g.village_habitation,
        g.ulb_name,
        g.lgd_district_code,
        g.lgd_mandal_code,
        g.lgd_village_code,
        g.population AS geo_population,
        g.households AS geo_households,
        ls.period_date AS latest_service_period,
        ls.footfall,
        ls.beneficiaries_served,
        ls.throughput_units,
        ls.occupancy_pct,
        ls.utilization_index,
        aa.catchments_served_count,
        aa.avg_distance_km,
        aa.avg_travel_time_min,
        aa.total_population_served,
        aa.total_households_served,
        aa.has_within_norm_catchment,
        COALESCE(
            sch.school_category,
            hosp.facility_level,
            phc.phc_type,
            awc.center_type,
            fps.fps_type,
            ps.police_station_type,
            park.park_type,
            cc.center_type,
            'GENERAL'
        ) AS subtype_classification,
        cd.citizen_district_id,
        cd.district_population,
        cd.district_households,
        cd.district_literacy_rate,
        cd.district_urbanization_pct
    FROM ap_community360.dim_facility f
    LEFT JOIN ap_community360.dim_facility_type ft
        ON f.facility_type_id = ft.facility_type_id
    LEFT JOIN ap_community360.dim_geography g
        ON f.geography_id = g.geography_id
    LEFT JOIN latest_service ls
        ON f.canonical_facility_id = ls.canonical_facility_id
        AND ls.rn = 1
    LEFT JOIN agg_access aa
        ON f.canonical_facility_id = aa.canonical_facility_id
    LEFT JOIN citizen_district cd
        ON UPPER(TRIM(g.district_name)) = cd.district_key
    LEFT JOIN ap_community360.dim_facility_school sch
        ON f.canonical_facility_id = sch.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_hospital hosp
        ON f.canonical_facility_id = hosp.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_phc phc
        ON f.canonical_facility_id = phc.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_anganwadi awc
        ON f.canonical_facility_id = awc.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_fps fps
        ON f.canonical_facility_id = fps.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_police_station ps
        ON f.canonical_facility_id = ps.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_park park
        ON f.canonical_facility_id = park.canonical_facility_id
    LEFT JOIN ap_community360.dim_facility_community_center cc
        ON f.canonical_facility_id = cc.canonical_facility_id
    LEFT JOIN complete_relations_40 c40
        ON f.canonical_facility_id = c40.canonical_facility_id
    WHERE c40.canonical_facility_id IS NULL
      AND f.facility_name IS NOT NULL
      AND f.facility_category IS NOT NULL
      AND f.operational_status IS NOT NULL
      AND f.latitude IS NOT NULL
      AND f.longitude IS NOT NULL
      AND g.district_name IS NOT NULL
      AND g.mandal_name IS NOT NULL
    ORDER BY RAND()
    LIMIT 30
)
SELECT * FROM complete_relations_40
UNION ALL
SELECT * FROM random_model_30;
