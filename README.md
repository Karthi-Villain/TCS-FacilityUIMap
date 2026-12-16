# AP Community 360 — State Facility Map

Interactive Andhra Pradesh State Facility Map dashboard built with **React + Vite + TypeScript + Leaflet** on the frontend and **Python 3.11 + FastAPI + Kerberos GSSAPI (Apache Impala)** on the backend.

---

## Key Features

- **70% / 30% Split-Screen Geo-Intelligence Layout**
  - **Left Panel (30%):** Search, District & Mandal cascading filters, Sort (`Name`, `Utilization`, `Population Served`), `GPS Only` & `Verified` toggles, and a **hierarchical multi-select checkbox tree** (`Category → Sub-category → Facility`) with indeterminate parent states.
  - **Right Panel (70%):** Interactive Andhra Pradesh map powered by **100% open-source Leaflet + OpenStreetMap** (`tile.openstreetmap.org`, zero API keys) with:
    - **Zoom-Level Progressive Disclosure:** State View (`zoom < 8`: AP State + 26 Districts + Major Cities) → District View (`zoom 8–9`: + 670 Mandals & Regional Towns) → Local View (`zoom ≥ 10`: + Villages & Habitations).
    - **AP-Focused Canvas:** Semi-transparent outside-AP mask (`Dim Outside AP States`) and `maxBounds` locked to Andhra Pradesh.
    - **Auto-Zoom Boundaries:** Clicking any District or Mandal on the map (or in the dropdown) smoothly zooms (`fitBounds`) to that boundary.
    - **Service Norm Radius & Detail Drawer:** Clicking a facility flies to it, draws its `service_norm_radius_km` catchment ring, and opens a non-PII detail drawer.
    - **Collapsible Top-Right `Map Layers` Menu** (closed by default) and **configurable auto-refresh polling** (`15s` / `30s` / `60s` / `Manual`).
- **AP DataLake Design Tokens:** Styled using the official CSS palette (`#0b2545` navy, `#d97706` gold accent, `#f8fafc` canvas, `#15803d` online/success).
- **Secured Backend:** Strict Pydantic v2 data-minimization schemas (no PII/raw audit fields exposed), parameterized Impala SQL queries, `GZipMiddleware`, CORS allowlist, and `TTLCache`.

---

## Project Structure

```text
FM/
├── backend/
│   ├── app/
│   │   ├── auth/kerberos.py          # Kerberos GSSAPI ticket & impyla connection
│   │   ├── repositories/
│   │   │   ├── csv_repo.py           # Local CSV fallback (query-impala-380405.csv)
│   │   │   └── impala_repo.py        # Parameterized Impala queries
│   │   ├── routers/
│   │   │   ├── facilities.py         # /api/v1/facilities, /filters, /health
│   │   │   └── geo.py                # /api/v1/geo/state, /mask, /districts, /mandals, /towns
│   │   ├── schemas/facility.py       # Minimized Pydantic v2 response models
│   │   ├── config.py                 # Env settings
│   │   └── main.py                   # FastAPI entrypoint
│   ├── data/boundaries/              # AP State, Mask, 26 Districts, 670 Mandals GeoJSONs
│   ├── .env.example
│   ├── .python-version               # 3.11
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.ts
│   │   ├── components/
│   │   │   ├── HeaderBar.tsx
│   │   │   ├── FilterSidebar.tsx
│   │   │   ├── FacilityMap.tsx
│   │   │   └── FacilityDrawer.tsx
│   │   ├── styles/tokens.css & app.css
│   │   ├── types/facility.ts
│   │   └── App.tsx
│   ├── package.json
│   └── vite.config.ts
├── community360_data_models_explanation.md
├── extract_x_complete_rows.txt       # Single-table SQL for X non-null complete rows
├── extract_facility_map_sample.sql   # Sample extraction SQL (40 complete + 30 random)
└── all_tables_15_rows.txt            # 15-row inspection SQLs for all 62 tables
```

---

## Setup Instructions

### 1. Backend Setup (Python 3.11 + FastAPI)

#### Option A: Local Development (CSV Sample Mode)
```bash
cd backend
python -m venv .venv

# Windows:
.\.venv\Scripts\activate
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Ensure DATA_SOURCE=csv and SAMPLE_CSV_PATH points to your exported CSV

uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API docs will be available at `http://127.0.0.1:8000/api/docs`.

#### Option B: Linux Production (Python 3.11 + Kerberos GSSAPI → Apache Impala)
1. Install OS-level Kerberos libraries on Linux:
   ```bash
   # RHEL / CentOS / Rocky:
   sudo yum install -y krb5-workstation krb5-devel gcc cyrus-sasl-gssapi
   # Ubuntu / Debian:
   sudo apt-get update && sudo apt-get install -y krb5-user libkrb5-dev libsasl2-dev libsasl2-modules-gssapi-mit gcc
   ```
2. Create a Python 3.11 virtual environment and install dependencies + Kerberos bindings:
   ```bash
   cd backend
   python3.11 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   pip install "kerberos>=1.3.1,<2.0.0" "gssapi>=1.8.3,<2.0.0"
   ```
3. Configure `backend/.env`:
   ```env
   DATA_SOURCE=impala
   IMPALA_HOST=impala.datalake.ap.gov.in
   IMPALA_PORT=21050
   IMPALA_USE_SSL=true
   IMPALA_AUTH_MECHANISM=GSSAPI
   IMPALA_KERBEROS_SERVICE_NAME=impala
   KRB5_PRINCIPAL=svc_c360_map@AP.GOV.IN
   KRB5_KTNAME=/etc/security/keytabs/svc_c360_map.keytab
   CORS_ORIGINS=https://your-frontend-domain.ap.gov.in
   ```
4. Start the FastAPI server:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
   ```

---

### 2. Frontend Setup (React + Vite + TypeScript)

Requires **Node.js 18+** (tested on Node v22.16.0).

```bash
cd frontend
npm install

# Development server (proxies /api -> http://127.0.0.1:8000):
npm run dev

# Production build:
npm run build
```
Open `http://127.0.0.1:5173/` in your browser.

---

### 3. Separate UAT / Production Deployment (Nginx / Reverse Proxy)

Public URLs mapped to internal server `10.96.46.103`:
- **Frontend UI:** `https://uat-data.ap.gov.in/DataLake/Citizen/Community360/` → `http://10.96.46.103:8524/DataLake/Citizen/Community360/`
- **Backend API:** `https://uat-data.ap.gov.in/DataLake/Citizen/Community360-api/<path>` → `http://10.96.46.103:8024/<path>`

#### A. Backend on `10.96.46.103:8024`
```bash
cd backend
source .venv/bin/activate
uvicorn app.main:app --host 10.96.46.103 --port 8024 --workers 4
```

#### B. Frontend on `10.96.46.103:8524` (`python -m http.server`)
1. Configure `frontend/.env`:
   ```env
   VITE_BASE_PATH=/DataLake/Citizen/Community360
   VITE_API_BASE_URL=/DataLake/Citizen/Community360-api
   VITE_DEFAULT_MAP_MODE=canvas
   ```
   - `VITE_DEFAULT_MAP_MODE`: `"canvas"` (Pure GeoJSON Canvas using `backend/data/boundaries`, zero external tiles) or `"osm"` (OpenStreetMap). Users can also switch between **OpenStreetMap** and **Canvas (No OSM)** on the spot from the map UI.

---

### 4. API Endpoints & Static Data Summary

| Endpoint | Description |
| :--- | :--- |
| `GET /api/v1/health` | Service health & active data source (`csv` / `impala`) |
| `GET /api/v1/health/validate-facts` | Validates row counts across `15` generic & domain-specific Community 360 fact tables |
| `GET /api/v1/facilities` | Returns filtered facilities (no default `LIMIT`; supports `district`, `mandal`, `city`, `category`, `sub_type`, `search`, `mapped_only`, `verified_only`, `sort_by`) |
| `GET /api/v1/filters` | Returns cascading filter options + `category_hierarchy` (23 categories, 24 sub-types, 28 districts from `category_types_static.json`) |
| `GET /api/v1/catalog` | Returns raw `category_types_static.json` metadata |
| `GET /api/v1/extract/refresh` | Crontab-friendly endpoint to re-extract Impala/CSV category counts, atomically update `category_types_static.json` & `.csv`, and clear live caches |
| `GET /api/v1/geo/state` | AP State outer boundary GeoJSON |
| `GET /api/v1/geo/mask` | Outside-AP mask GeoJSON |
| `GET /api/v1/geo/districts` | 26 AP District boundaries GeoJSON |
| `GET /api/v1/geo/mandals` | 670 AP Mandal boundaries GeoJSON |
| `GET /api/v1/geo/towns` | Major AP cities & towns with exact lat/lon |
2. Build and stage under `DataLake/Citizen/Community360`:
   ```bash
   cd frontend
   npm run build
   mkdir -p /srv/community360-ui/DataLake/Citizen/Community360
   cp -r dist/* /srv/community360-ui/DataLake/Citizen/Community360/
   cd /srv/community360-ui
   python3.11 -m http.server 8524 --bind 10.96.46.103
   ```
   The UI is then accessible at `http://10.96.46.103:8524/DataLake/Citizen/Community360/` and calls `/DataLake/Citizen/Community360-api/api/v1/...`.

#### C. Automated Static Data Refresh via Crontab
Schedule the `GET /api/v1/extract/refresh` endpoint in `crontab` to re-extract Impala category/sub-type/district counts, atomically update `category_types_static.json` & `category_types_static.csv`, and clear the live API cache:
```cron
# Run daily at 2:00 AM
0 2 * * * curl -sf "http://10.96.46.103:8024/api/v1/extract/refresh" >> /var/log/c360_extract.log 2>&1
```
