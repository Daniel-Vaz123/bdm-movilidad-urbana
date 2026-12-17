# Implementation Plan: BDM-1301 Movilidad Urbana

## Overview

This plan builds the platform in 14 ordered groups, following the dependency graph at the bottom. Each group maps to one course topic or one architectural layer, so team members can work in parallel within a wave once prerequisite waves are complete.

## Tasks

- [ ] 1. Set up project scaffold and environment configuration
  - [ ] 1.1 Create top-level directory structure: `backend/`, `database/sql/`, `database/seed/`, `etl/`, `frontend/`
    _Requirements: 1.1_
  - [ ] 1.2 Write `.env.example` with all required variables (`DB_ENGINE`, `POSTGRES_*`, `SQLSERVER_CONN_STR`, `MONGO_URI`, `COSMOS_URI`, `API_BASE_URL`, `ON_TIME_TOLERANCE_MINUTES`, `SEED_SOURCE_FILE`, `VITE_AZURE_MAPS_KEY`)
    _Requirements: 1.2_
  - [ ] 1.3 Write `docker-compose.yml` defining `postgres` (postgres:16-alpine, port 5432, healthcheck), `mongodb` (mongo:7, port 27017, healthcheck), and `backend` (port 8000, `depends_on: service_healthy`), all on `bdm-net`
    _Requirements: 1.3_
  - [ ] 1.4 Write root `README.md` with sections: Local Setup, Environment Variables, Seed Script, ETL, Tests, and Azure Deployment
    _Requirements: 1.4_
  - [ ] 1.5 Add `.gitignore` excluding `.env`, `__pycache__/`, `*.pyc`, `node_modules/`, `dist/`, `.pytest_cache/`
    _Requirements: 1.1_

- [ ] 2. Write SQL schema and indexes
  - [ ] 2.1 Write `database/sql/00_schema.sql`: CREATE TABLE for `rutas`, `paradas`, `horarios`, `registros_arribo` (with computed `retraso_min`), `incidencias`, `resumenes_diarios`, and `bitacora_incidencias`
    _Requirements: 2.1, 2.2_
  - [ ] 2.2 Write `database/sql/01_indexes.sql`: CREATE INDEX on `registros_arribo(fecha_hora_real_arribo)`, `(id_parada)`, `(id_ruta)` and `incidencias(id_ruta)`
    _Requirements: 2.3_

- [ ] 3. Write SQL server-side objects (views, functions, procedures, triggers)
  - [ ] 3.1 Write `database/sql/02_views.sql`: `vw_puntualidad_ruta`, `vw_demanda_horaria`, `vw_resumen_incidencias` with inline comments
    _Requirements: 4.1, 4.2, 4.3_
  - [ ] 3.2 Write `database/sql/03_functions.sql`: `fn_calcular_retraso_min` (NULL-safe, returns NUMERIC) and `fn_clasificar_puntualidad` (returns VARCHAR label)
    _Requirements: 4.4, 4.5_
  - [ ] 3.3 Write `database/sql/04_stored_procedures.sql`: `sp_registrar_arribo`, `sp_generar_resumen_diario`, `sp_consultar_reporte_maestro_detalle` — each with header comment and commented SQL Server equivalent
    _Requirements: 4.6, 4.7, 4.8_
  - [ ] 3.4 Write `database/sql/05_triggers.sql`: `trg_audit_incidencias_insert`, `trg_audit_incidencias_update`, `trg_validate_arribo_aforo`, `trg_validate_arribo_fecha` — PostgreSQL syntax with commented SQL Server equivalents
    _Requirements: 4.9, 4.10, 4.11, 4.12_

- [ ] 4. Write seed script (initial data ingestion)
  - [ ] 4.1 Implement seed script skeleton in `database/seed/seed_data.py`: read `.env`, build SQL and NoSQL connections with `DB_ENGINE` switch, define `main()` entry point
    _Requirements: 1.2, 3.1_
  - [ ] 4.2 Define CDMX route and stop data: at least 10 routes (Metro, Metrobús, Cablebús, Troncal) with real `color_hex`, and at least 80 stops with verified CDMX/EDOMEX `latitud`/`longitud` coordinates
    _Requirements: 3.1_
  - [ ] 4.3 Implement schedule generation: 500 records across routes and stops with realistic 05:00–23:00 time windows
    _Requirements: 3.1_
  - [ ] 4.4 Implement arrival record generation: 2 000 records with randomized delays within valid aforo and date constraints
    _Requirements: 3.1_
  - [ ] 4.5 Implement incident generation: 100 records with varied `severidad` and `tipo`
    _Requirements: 3.1_
  - [ ] 4.6 Implement idempotency check: query `rutas` count before inserting; if rows exist log a warning and skip
    _Requirements: 3.3_
  - [ ] 4.7 Implement `SEED_SOURCE_FILE` branch: load route/stop data from CSV when env var is set
    _Requirements: 3.4_
  - [ ] 4.8 Implement NoSQL upsert: upsert one `rutas_detalle` document per route into MongoDB after SQL inserts
    _Requirements: 3.2_

- [ ] 5. Build backend foundation
  - [ ] 5.1 Write `backend/requirements.txt` and `backend/Dockerfile` (python:3.12-slim, port 8000)
    _Requirements: 6.7_
  - [ ] 5.2 Write `backend/app/core/config.py`: `Settings` class with pydantic-settings; expose `get_settings()` singleton dependency
    _Requirements: 1.2_
  - [ ] 5.3 Write `backend/app/db/sql_client.py`: psycopg2 / pyodbc connection factory; expose `get_sql_conn()` dependency
    _Requirements: 6.1_
  - [ ] 5.4 Write `backend/app/db/nosql_client.py`: pymongo / Cosmos DB client factory; expose `get_nosql_db()` dependency
    _Requirements: 6.1_
  - [ ] 5.5 Write `backend/app/main.py`: FastAPI app with CORS (`allow_origins=["*"]`, all methods, all headers), router registration under `/api`, and `/health` endpoint
    _Requirements: 6.5_

- [ ] 6. Build backend models and repositories
  - [ ] 6.1 Write Pydantic v2 models in `backend/app/models/`: `RouteOut`, `StopOut`, `ArrivalCreate`, `ArrivalOut`, `IncidentCreate`, `IncidentUpdate`, `IncidentOut`
    _Requirements: 6.3_
  - [ ] 6.2 Write `backend/app/repositories/route_repo.py`: `list_routes()`, `get_route_by_id()`
    _Requirements: 6.2_
  - [ ] 6.3 Write `backend/app/repositories/stop_repo.py`: `list_stops()`
    _Requirements: 6.2_
  - [ ] 6.4 Write `backend/app/repositories/arrival_repo.py`: `create_arrival()` calling `sp_registrar_arribo`; `list_arrivals()` with pagination
    _Requirements: 6.2_
  - [ ] 6.5 Write `backend/app/repositories/incident_repo.py`: `list_incidents()`, `create_incident()`, `update_incident()`, `soft_delete_incident()` — parameterised queries; return `None` when not found
    _Requirements: 6.2, 6.4_
  - [ ] 6.6 Write `backend/app/repositories/dashboard_repo.py`: `get_kpis()` and `get_demand()` querying the SQL views
    _Requirements: 6.2_
  - [ ] 6.7 Write `backend/app/repositories/etl_repo.py`: `get_latest_run()` and `upsert_run_metadata()` on `etl_runs` NoSQL collection
    _Requirements: 6.2_

- [ ] 7. Build backend services and routers
  - [ ] 7.1 Write `backend/app/services/route_service.py`, `stop_service.py`, `arrival_service.py`: thin orchestration; raise `HTTPException(404)` when repo returns `None`
    _Requirements: 6.3, 6.4_
  - [ ] 7.2 Write `backend/app/services/incident_service.py`: CRUD orchestration; translate DB constraint errors to `HTTPException(400)`
    _Requirements: 6.3, 6.4_
  - [ ] 7.3 Write `backend/app/services/dashboard_service.py` and `etl_service.py`: compose KPI response; `trigger_run()` launches ETL as async background task
    _Requirements: 6.2_
  - [ ] 7.4 Write all router modules in `backend/app/routers/` wiring each endpoint to its service; return `{data, total, page, page_size}` envelope on list endpoints
    _Requirements: 6.2_
  - [ ] 7.5 Implement `GET /health`: probe SQL with `SELECT 1` and NoSQL with `ping`; always respond without raising
    _Requirements: 6.6_

- [ ] 8. Build ETL pipeline
  - [ ] 8.1 Write `etl/etl_movilidad.py` skeleton: load `.env`, create connections, define five stage functions, wrap in try/except that writes an error document to `etl_runs`
    _Requirements: 5.1, 5.8_
  - [ ] 8.2 Implement `extract()`: query `registros_arribo JOIN paradas JOIN rutas` into a Pandas DataFrame; log record count
    _Requirements: 5.1_
  - [ ] 8.3 Implement `transform()`: drop NULL `fecha_hora_real_arribo` rows; compute `retraso_min`; assign `franja_horaria`; apply IQR outlier removal per group; compute `puntualidad_pct`, `retraso_promedio_min`, `demanda_total`
    _Requirements: 5.2, 5.3, 5.4, 5.5, 5.6_
  - [ ] 8.4 Implement `load_sql()`: call `sp_generar_resumen_diario` or upsert into `resumenes_diarios`; log count
    _Requirements: 5.1_
  - [ ] 8.5 Implement `load_nosql()`: upsert `agregados_etl` documents; update `kpis` in `rutas_detalle`
    _Requirements: 5.1_
  - [ ] 8.6 Implement `log_run()`: insert `etl_runs` document with timing, counts, and `estado`
    _Requirements: 5.8_
  - [ ] 8.7 Write `etl/analisis_etl.ipynb`: labeled cells for each transform step; three visualizations (puntualidad bar, delay histogram, demand heatmap); verify with `nbconvert --execute`
    _Requirements: 5.7_

- [ ] 9. Build frontend foundation
  - [ ] 9.1 Initialise Vite + React 18 project; install MUI v5, Chart.js, react-chartjs-2, react-leaflet, Axios, prop-types
    _Requirements: 7.1, 7.2_
  - [ ] 9.2 Configure `frontend/vite.config.js` with `/api` proxy to `http://localhost:8000` on port 5173
    _Requirements: 7.7_
  - [ ] 9.3 Write `frontend/src/theme.js`: MUI theme with all design tokens and card border/elevation overrides
    _Requirements: 7.5_
  - [ ] 9.4 Write `frontend/src/utils/resolveIcon.js`: individual MUI icon imports; `resolveIcon(name)` with `HelpOutline` fallback
    _Requirements: 7.3_
  - [ ] 9.5 Write `frontend/src/utils/api.js`: Axios instance with `baseURL: '/api'`
    _Requirements: 7.7_
  - [ ] 9.6 Write `frontend/src/utils/csvExport.js`: prepend UTF-8 BOM, build CSV string, trigger browser download
    _Requirements: 10.4_
  - [ ] 9.7 Write `frontend/src/components/ErrorBoundary.jsx`: class component with styled fallback card and reload button
    _Requirements: 7.4_
  - [ ] 9.8 Write `frontend/src/main.jsx`: wrap `<App />` in `<ErrorBoundary>` and `<ThemeProvider>`
    _Requirements: 7.4_

- [ ] 10. Build frontend layout shell
  - [ ] 10.1 Write `frontend/src/components/shared/StatusDot.jsx`: colored circle accepting `status` prop
    _Requirements: 7.6_
  - [ ] 10.2 Write `frontend/src/components/shared/KpiCard.jsx`: MUI Card with icon, label, value, trend badge; PropTypes
    _Requirements: 8.1_
  - [ ] 10.3 Write `frontend/src/components/shared/SkeletonLoader.jsx`: MUI Skeleton wrapper accepting `variant` prop
    _Requirements: 8.5_
  - [ ] 10.4 Write `frontend/src/components/Layout/TopBar.jsx`: AppBar with status dots; poll `/api/health` every 30 s
    _Requirements: 7.6, 7.8_
  - [ ] 10.5 Write `frontend/src/components/Layout/Sidebar.jsx`: collapsible MUI Drawer with four nav items using `resolveIcon`
    _Requirements: 7.6_
  - [ ] 10.6 Write `frontend/src/components/Layout/AppLayout.jsx`: compose TopBar + Sidebar + `<Outlet />`; manage sidebar state
    _Requirements: 7.6_
  - [ ] 10.7 Write `frontend/src/App.jsx`: React Router with `<AppLayout>` shell and routes for `/`, `/map`, `/reports`, `/monitor`
    _Requirements: 7.1_

- [ ] 11. Build Executive Dashboard page
  - [ ] 11.1 Write `frontend/src/pages/Dashboard/DashboardPage.jsx`: fetch `/api/dashboard/kpis` and `/api/dashboard/demand`; show `SkeletonLoader` while loading; lay out four `KpiCard` and two charts in MUI Grid
    _Requirements: 8.1, 8.5_
  - [ ] 11.2 Write `frontend/src/pages/Dashboard/DemandChart.jsx`: Bar chart via react-chartjs-2 with franja on x-axis and cyan bars
    _Requirements: 8.2_
  - [ ] 11.3 Write `frontend/src/pages/Dashboard/PuntualidadChart.jsx`: HorizontalBar chart; color each bar by puntualidad threshold (emerald/amber/red)
    _Requirements: 8.3_
  - [ ] 11.4 Write `frontend/src/pages/Dashboard/EtlSummaryCard.jsx`: Card with last-run info and "Run ETL" button posting to `/api/etl/run` with loading spinner
    _Requirements: 8.4_

- [ ] 12. Build Interactive Map page
  - [ ] 12.1 Write `frontend/src/pages/Map/MapPage.jsx`: Leaflet `MapContainer` centered on CDMX, zoom 11; fetch routes and stops; render `RoutePolyline` and `StopMarker`; include filter panel
    _Requirements: 9.1, 9.5_
  - [ ] 12.2 Write `frontend/src/pages/Map/RoutePolyline.jsx`: Leaflet `Polyline` colored by `route.color_hex`; hover tooltip with route name
    _Requirements: 9.2_
  - [ ] 12.3 Write `frontend/src/pages/Map/StopMarker.jsx`: `CircleMarker` colored by puntualidad status; click opens `Popup` with stop metrics
    _Requirements: 9.3, 9.4_
  - [ ] 12.4 Implement filter controls in `MapPage.jsx`: route dropdown and status radio; filter polylines and markers client-side
    _Requirements: 9.5_
  - [ ] 12.5 Implement optional Azure Maps tile layer toggle when `VITE_AZURE_MAPS_KEY` is set
    _Requirements: 9.6_

- [ ] 13. Build Master-Detail Reports page and Incident Monitor
  - [ ] 13.1 Write `frontend/src/pages/Reports/ReportsPage.jsx`: fetch master-detail data; render search input, table, Export CSV button, and Print button
    _Requirements: 10.1, 10.3_
  - [ ] 13.2 Write `frontend/src/pages/Reports/MasterDetailTable.jsx`: expandable MUI Table; on expand fetch detail rows from `/api/reports/master-detail?id_ruta={id}`
    _Requirements: 10.1, 10.2_
  - [ ] 13.3 Implement debounced client-side search (300 ms) in `ReportsPage.jsx`
    _Requirements: 10.3_
  - [ ] 13.4 Implement CSV export calling `csvExport` utility; filename `reporte_rutas_YYYY-MM-DD.csv`
    _Requirements: 10.4_
  - [ ] 13.5 Implement print styles hiding sidebar, AppBar, and controls; show table with platform name and timestamp header
    _Requirements: 10.5_
  - [ ] 13.6 Write `frontend/src/pages/Monitor/MonitorPage.jsx`: layout with incident table and ETL metadata panel; holds shared Snackbar state
    _Requirements: 11.1, 11.5_
  - [ ] 13.7 Write `frontend/src/pages/Monitor/IncidentTable.jsx`: paginated MUI Table with edit and delete icons; refresh on successful CRUD
    _Requirements: 11.1_
  - [ ] 13.8 Write `frontend/src/pages/Monitor/IncidentForm.jsx`: MUI Dialog with route/stop dropdowns, type, description, severity; POST or PUT based on `mode` prop
    _Requirements: 11.2, 11.3_
  - [ ] 13.9 Implement delete confirmation dialog in `IncidentTable.jsx` calling `DELETE /api/incidents/{id}`
    _Requirements: 11.4_
  - [ ] 13.10 Write `frontend/src/pages/Monitor/EtlMetadataPanel.jsx`: Card fetching `/api/etl/status` and displaying all run fields
    _Requirements: 11.5_
  - [ ] 13.11 Wire Snackbar feedback in `MonitorPage.jsx`: success (green) and error (red) after every CRUD operation
    _Requirements: 11.6, 11.7_

- [ ] 14. Write tests
  - [ ] 14.1 Write pytest unit tests for ETL transform: fixture with known NULLs verifying row count after cleanup (Property 7); fixture with known delays verifying `puntualidad_pct` formula (Property 6)
    _Requirements: 5.2, 5.4_
  - [ ] 14.2 Write pytest integration tests for SQL functions: `fn_calcular_retraso_min` with NULL args and known pairs (Property 1); `fn_clasificar_puntualidad` at boundary values ±0.01 around 3 and 10 (Property 2)
    _Requirements: 4.4, 4.5_
  - [ ] 14.3 Write pytest integration tests for triggers and constraints: aforo overflow rejected (Property 3); future date rejected (Property 4); INSERT incident creates audit row; UPDATE incident creates audit row with before/after (Property 5)
    _Requirements: 4.9, 4.10, 4.11, 4.12_
  - [ ] 14.4 Write pytest API tests using `httpx.AsyncClient`: 422 on missing fields; 404 on missing resource; `/health` returns `connected` when containers are up (Property 10)
    _Requirements: 6.3, 6.4, 6.6_
  - [ ] 14.5 Write Vitest + React Testing Library tests: `KpiCard` color prop; `resolveIcon` fallback for unknown name (Property 9); `ErrorBoundary` renders fallback on throw; `csvExport` starts with BOM bytes (Property 8)
    _Requirements: 7.3, 7.4, 8.1, 10.4_

## Notes

- Tasks 2–4 (SQL objects and seed) can be developed in parallel with tasks 5–7 (backend layers) once task 1 is complete, since they share only the Docker network and `.env` configuration.
- Tasks 8 (ETL) and 9 (frontend foundation) can start as soon as the backend foundation (task 5) is in place; they do not depend on each other.
- The optional task 12.5 (Azure Maps tile layer) is marked with `*` and can be deferred without affecting any other task.
- Run `docker compose up --build` before executing the seed script or any integration tests.
- The ETL notebook must pass `jupyter nbconvert --to notebook --execute etl/analisis_etl.ipynb` as a smoke test before final submission.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2", "1.3", "1.4", "1.5"] },
    { "id": 1, "tasks": ["2.1", "2.2"] },
    { "id": 2, "tasks": ["3.1", "3.2", "3.3", "3.4"] },
    { "id": 3, "tasks": ["4.1", "4.2", "4.3", "4.4", "4.5", "4.6", "4.7", "4.8"] },
    { "id": 4, "tasks": ["5.1", "5.2", "5.3", "5.4", "5.5"] },
    { "id": 5, "tasks": ["6.1", "6.2", "6.3", "6.4", "6.5", "6.6", "6.7"] },
    { "id": 6, "tasks": ["7.1", "7.2", "7.3", "7.4", "7.5", "8.1", "8.2", "8.3", "8.4", "8.5", "8.6", "8.7", "9.1", "9.2", "9.3", "9.4", "9.5", "9.6", "9.7", "9.8"] },
    { "id": 7, "tasks": ["10.1", "10.2", "10.3", "10.4", "10.5", "10.6", "10.7"] },
    { "id": 8, "tasks": ["11.1", "11.2", "11.3", "11.4", "12.1", "12.2", "12.3", "12.4", "12.5", "13.1", "13.2", "13.3", "13.4", "13.5", "13.6", "13.7", "13.8", "13.9", "13.10", "13.11"] },
    { "id": 9, "tasks": ["14.1", "14.2", "14.3", "14.4", "14.5"] }
  ]
}
```
