# AP Community 360 & Citizen 360 — Data Model Explanation & State Benefits

This document explains the canonical data models defined in `DDL Community360.docx` (`ap_community360`) and `C360_dimension_DDLs` (`ap_citizen360`), how they connect to power a **State Facility Map UI**, and the governance benefits each model provides.

---

## 1. Architecture Overview: Bridging People & Places

- **`ap_community360` (Place / Facility-Centric):** Models physical public and private infrastructure using a conformed **spine** (`dim_facility`) keyed by `canonical_facility_id`, a **taxonomy** (`dim_facility_type`), **1:1 subtype tables** (`dim_facility_<subtype>`), and **fact tables** for service utilization, catchment accessibility, and coverage.
- **`ap_citizen360` (Person / Household-Centric):** Models citizens, households, family relationships, assets, and welfare profiles.
- **The Bridge:** Both schemas join on `dim_geography.geography_id` (and administrative names / LGD codes), while spatial fields (`latitude`, `longitude`, `geohash`, `h3_index`, `boundary_wkt`) enable map rendering, clustering, heatmaps, and proximity analysis in the Facility Map UI.

---

## 2. Community 360 Core & Spine Models (`ap_community360`)

| Model | Purpose & Key Columns | State-Level Benefits |
| :--- | :--- | :--- |
| **`dim_facility_type`** | Reference taxonomy (`facility_type_id`, `type_code`, `type_category`, `sector`, `governing_department`, `service_norm_radius_km`). | Standardizes planning norms (e.g., max travel radius per facility type) across departments and drives layer filtering in the Facility Map UI. |
| **`dim_geography`** | Shared conformed geography spine (`geography_id`, `geo_level` from `STATE` down to `HABITATION`/`WARD`, LGD codes, `boundary_wkt`, `population`, `households`, `area_sqkm`). | Single source of truth for administrative boundaries, choropleth map layers, and joining Citizen 360 demand with Community 360 supply. |
| **`dim_facility`** | Conformed supertype spine (SCD2 via `valid_from`/`valid_to`/`is_current`, coordinates, `geohash`, `h3_index`, `condition_grade`, `construction_year`, `estimated_replacement_cost_inr`). | Eliminates duplicate facility registries across departments, tracks asset lifecycle/condition, and supports budget estimation for infrastructure upgrades. |
| **`fact_facility_service`** | Facility utilization over time (`period_date`, `footfall`, `beneficiaries_served`, `throughput_units`, `occupancy_pct`, `utilization_index`). | Identifies overcrowded vs. underutilized facilities so the state can reallocate staff, supplies, and capital expenditure. |
| **`fact_facility_access`** | Habitation-to-facility catchment bridge (`distance_km`, `travel_time_min`, `is_nearest_of_type`, `within_norm_distance`, `population_served`, `households_served`). | Pinpoints "service deserts" where citizens live outside prescribed travel norms, guiding where to build new facilities. |

---

## 3. Community 360 Domain Subtype & Fact Models (`ap_community360`)

### 3.1 Education & Child Welfare
- **Tables:**
  - `dim_facility_school`
  - `dim_facility_anganwadi` (+ `fact_facility_anaganwadi_service`, `fact_facility_angwanwadi_access`, `fact_facility_coverage_angwanwadi`)
  - `dim_facility_community_hostel` (+ `fact_facility_access_community_hostel`)
- **State Benefits:**
  - Tracks UDISE+ school infrastructure (toilets, drinking water, smart classrooms, CWSN facilities, student-teacher ratios).
  - Monitors Anganwadi nutrition/THR/PSE commodity delivery and 2 km access norms for children, pregnant women, and lactating mothers.
  - Identifies hostel capacity and seat-access gaps for students in remote areas.

### 3.2 Healthcare & Emergency Medical
- **Tables:**
  - `dim_facility_hospital`
  - `dim_facility_phc` (+ `fact_facility_service_phc`, `fact_facility_access_phc`, `fact_facility_coverage_phc`)
  - `dim_facility_blood_bank` (+ `fact_facility_access_blood_bank`, `fact_facility_coverage_blood_bank`)
- **State Benefits:**
  - Maps bed, ICU, maternity, and emergency capacity alongside Aarogyasri & PMJAY empanelment.
  - Tracks doctor-to-bed ratios, 24x7 availability, and PHC catchment coverage.
  - Monitors blood bank storage, cold-chain, component separation, and apheresis readiness to reduce maternal and emergency mortality.

### 3.3 Food Security & Rural Agriculture
- **Tables:**
  - `dim_facility_fps` (+ `fact_facility_access_fps`, `fact_facility_service_fps`, `fact_facility_coverage_fps`)
  - Rythu Bharosa Kendra (RBK) facts: `fact_facility_service_rbk`, `fact_facility_access_rbk`
- **State Benefits:**
  - Monitors Fair Price Shop (ration) ePoS and biometric authentication readiness, commodity distribution, and subsidy utilization.
  - Tracks farmer access and service throughput at RBK agricultural centers.

### 3.4 Water, Power & Civic Infrastructure
- **Tables:**
  - `dim_facility_electricity_epdcl` (+ `fact_facility_access_electricity_infra`, `fact_facility_service_electricity`)
  - `dim_facility_reservoir` (+ `fact_facility_service_reservoir`)
  - `dim_facility_over_head_water_tank`
  - `dim_facility_storm_water_drain`
  - `dim_facility_dam` (+ `fact_dam_observation`)
- **State Benefits:**
  - Tracks electricity feeder/SCADA/smart-meter coverage and unelectrified households.
  - Monitors dam storage utilization (`capacity_utilization_pct`), reservoir safe/unsafe water yield (`safe_lpd`, `unsafe_lpd`), overhead tank chlorination/water-level sensors, and storm-water drain connectivity for flood mitigation.

### 3.5 Public Safety & Emergency Response
- **Tables:**
  - `dim_facility_police_station` (+ `fact_facility_access_police_station`, `fact_facility_service_police_station`)
  - Fire Station facts: `fact_facility_coverage_fire_station`, `fact_facility_access_fire_station`
- **State Benefits:**
  - Measures police FIR/case disposal, patrol coverage, women help-desk volume, and emergency response times.
  - Evaluates fire station response distance/time thresholds to optimize station placement and emergency dispatch.

### 3.6 Civic, Recreation & Cultural
- **Tables:** `dim_facility_park`, `dim_facility_community_center`, `dim_facility_worship`
- **State Benefits:**
  - Inventories urban green spaces (walking tracks, open gyms, lighting), disabled-friendly community halls, and endowment/protocol-enabled religious sites for urban livability and event/crowd management.

---

## 4. Citizen 360 Models (`ap_citizen360`)

| Model Group | Tables | State-Level Benefits |
| :--- | :--- | :--- |
| **Admin Hierarchy** | `dim_state`, `dim_district`, `dim_mandal`, `dim_village` | Provides macro-level KPIs (population, households, literacy, sex ratio, urbanization, ration cards, vehicles, property tax coverage) for state and district dashboards. |
| **Identity & Household** | `dim_person`, `dim_household`, `dim_family_member` | Links individuals, family trees, eKYC status, disability status, and household lat/long coordinates to overlay citizen demand directly onto the Facility Map. |
| **Agriculture & Land** | `dim_agriculture_profile`, `dim_crop_sale`, `dim_land` | Targets farmer subsidies (PM-KISAN, Rythu Bharosa, PMFBY), tracks paddy/non-paddy sales, and verifies land/irrigation/encumbrance records. |
| **Health & Education** | `dim_health_profile`, `dim_student` | Connects ABHA/Aarogyasri/PMJAY health risks (pregnancy, chronic conditions) to nearby PHCs/hospitals, and tracks APAAR IDs, dropouts, and scholarships against nearby schools/hostels. |
| **Economy, Assets & Utilities** | `dim_occupation`, `dim_epfo_contribution`, `dim_tax_profile`, `dim_property`, `dim_utility_connection`, `dim_vehicle`, `dim_vehicle_compliance` | Enables formal employment/tax analytics, property tax & utility (LPG/electricity/water) saturation tracking, and RTO vehicle safety/insurance compliance monitoring. |

---

## 5. DDL Notes Observed During Inspection
- In `DDL Community360.docx`, `fact_facility_access_fire_station` has shifted column data types in the source document (e.g., `geography_id STRING`, `canonical_facility_id INT`, `travel_time_min BOOLEAN`).
- In `C360_dimension_DDLs`, `dim_agriculture_profile` contains trailing double commas (`,,`) on `land_reg_nos` (line 12) and `linked_scheme_ids` (line 25).
