# Design Document

## Overview

The **BDM-1301 Movilidad Urbana** platform is a full-stack urban-transit analytics system built for academic demonstration. It integrates four course topics into one cohesive codebase:

1. SQL + NoSQL connectivity and initial ingestion (`database/`, `backend/`)
2. n-tier client-server architecture with Docker containers (`backend/app/`)
3. Server-side database programming and ETL (`database/sql/`, `etl/`)
4. Modern SPA frontend (`frontend/`)

The system models Metro, Metrobús, Cablebús, and trunk-route data for the Zona Metropolitana del Valle de México using semi-realistic data with real CDMX geographic coordinates. The entire platform starts with `docker compose up --build` and can be deployed to Azure with minor environment-variable changes.

**Key architectural decisions:**

- PostgreSQL as the primary relational engine (Docker local); SQL Server / Azure SQL configurable via `.env`.
- MongoDB as the primary document store (Docker local); Azure Cosmos DB (Mongo API) configurable via `.env`.
- FastAPI backend with strict layer separation; all business logic lives in services, all SQL objects are pre-compiled in the database.
- React 18 SPA fronted by Vite's dev-proxy on port 5173; production build served as static files.
- All secrets and connection strings stay in `.env`; never committed to git.

---

## Architecture

### High-Level Component Diagram

```mermaid
graph TD
    Browser["Browser\n(React SPA · port 5173)"]
    Vite["Vite Dev Server\n(proxy /api → 8000)"]
    API["FastAPI Backend\n(port 8000)"]
    PG["PostgreSQL\n(port 5432)"]
    MONGO["MongoDB\n(port 27017)"]
    ETL["ETL Script\netl/etl_movilidad.py"]
    SEED["Seed Script\ndatabase/seed/seed_data.py"]

    Browser --> Vite
    Vite --> API
    API --> PG
    API --> MONGO
    ETL --> PG
    ETL --> MONGO
    SEED --> PG
    SEED --> MONGO
```

### Docker Compose Services

| Service | Image | Port | Purpose |
|---|---|---|---|
| `postgres` | `postgres:16-alpine` | 5432 | Relational DB |
| `mongodb` | `mongo:7` | 27017 | Document DB |
| `backend` | custom `Dockerfile` | 8000 | FastAPI API |

All three services share a Docker bridge network named `bdm-net`. The backend service waits for `postgres` and `mongodb` health checks before starting via `depends_on: condition: service_healthy`.

### Backend Layer Architecture

```mermaid
graph LR
    R["routers/\n(HTTP boundary)"]
    S["services/\n(business logic)"]
    RP["repositories/\n(DB access)"]
    DB["databases\n(SQL + NoSQL)"]

    R --> S --> RP --> DB
```

Dependency injection is handled through FastAPI's `Depends()` system. Each request traverses: router → service → repository → database driver. No layer skips another.

---

## Directory Structure

```
bdm-movilidad-urbana/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── README.md
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py                  # FastAPI app factory, CORS, router registration
│       ├── core/
│       │   └── config.py            # Pydantic Settings reading .env
│       ├── db/
│       │   ├── sql_client.py        # SQLAlchemy / psycopg2 engine factory
│       │   └── nosql_client.py      # pymongo / azure-cosmos client factory
│       ├── models/
│       │   ├── route.py
│       │   ├── stop.py
│       │   ├── arrival.py
│       │   └── incident.py
│       ├── repositories/
│       │   ├── route_repo.py
│       │   ├── stop_repo.py
│       │   ├── arrival_repo.py
│       │   ├── incident_repo.py
│       │   ├── dashboard_repo.py
│       │   └── etl_repo.py
│       ├── services/
│       │   ├── route_service.py
│       │   ├── arrival_service.py
│       │   ├── incident_service.py
│       │   ├── dashboard_service.py
│       │   └── etl_service.py
│       └── routers/
│           ├── routes.py
│           ├── stops.py
│           ├── arrivals.py
│           ├── incidents.py
│           ├── dashboard.py
│           ├── reports.py
│           └── etl.py
│
├── database/
│   ├── seed/
│   │   └── seed_data.py
│   └── sql/
│       ├── 00_schema.sql            # CREATE TABLE statements
│       ├── 01_indexes.sql
│       ├── 02_views.sql             # vw_puntualidad_ruta, vw_demanda_horaria, vw_resumen_incidencias
│       ├── 03_functions.sql         # fn_calcular_retraso_min, fn_clasificar_puntualidad
│       ├── 04_stored_procedures.sql # sp_registrar_arribo, sp_generar_resumen_diario, sp_consultar_reporte_maestro_detalle
│       └── 05_triggers.sql          # trg_audit_incidencias_*, trg_validate_arribo
│
├── etl/
│   ├── etl_movilidad.py
│   └── analisis_etl.ipynb
│
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── main.jsx                 # App root with ErrorBoundary
        ├── App.jsx                  # Router + theme provider
        ├── theme.js                 # MUI theme with design tokens
        ├── utils/
        │   ├── resolveIcon.js       # Centralized MUI icon imports
        │   ├── api.js               # Axios instance with base URL
        │   └── csvExport.js         # UTF-8 BOM CSV helper
        ├── components/
        │   ├── ErrorBoundary.jsx
        │   ├── Layout/
        │   │   ├── AppLayout.jsx
        │   │   ├── Sidebar.jsx
        │   │   └── TopBar.jsx
        │   └── shared/
        │       ├── KpiCard.jsx
        │       ├── StatusDot.jsx
        │       └── SkeletonLoader.jsx
        └── pages/
            ├── Dashboard/
            │   ├── DashboardPage.jsx
            │   ├── DemandChart.jsx
            │   ├── PuntualidadChart.jsx
            │   └── EtlSummaryCard.jsx
            ├── Map/
            │   ├── MapPage.jsx
            │   ├── RoutePolyline.jsx
            │   └── StopMarker.jsx
            ├── Reports/
            │   ├── ReportsPage.jsx
            │   └── MasterDetailTable.jsx
            └── Monitor/
                ├── MonitorPage.jsx
                ├── IncidentTable.jsx
                ├── IncidentForm.jsx
                └── EtlMetadataPanel.jsx
```

---

## Data Models

### SQL Schema

#### `rutas`
```sql
CREATE TABLE rutas (
    id          SERIAL PRIMARY KEY,
    nombre      VARCHAR(100) NOT NULL,
    tipo        VARCHAR(50)  NOT NULL,  -- Metro, Metrobús, Cablebús, Troncal
    color_hex   CHAR(7)      NOT NULL,  -- e.g. '#E91E63'
    activa      BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

#### `paradas`
```sql
CREATE TABLE paradas (
    id               SERIAL PRIMARY KEY,
    id_ruta          INT          NOT NULL REFERENCES rutas(id),
    nombre           VARCHAR(100) NOT NULL,
    orden_en_ruta    SMALLINT     NOT NULL,
    latitud          NUMERIC(9,6) NOT NULL,
    longitud         NUMERIC(9,6) NOT NULL,
    capacidad_maxima INT          NOT NULL DEFAULT 500
);
```

#### `horarios`
```sql
CREATE TABLE horarios (
    id                      SERIAL PRIMARY KEY,
    id_parada               INT         NOT NULL REFERENCES paradas(id),
    id_ruta                 INT         NOT NULL REFERENCES rutas(id),
    hora_programada_arribo  TIME        NOT NULL,
    hora_programada_salida  TIME        NOT NULL,
    dias_operacion          VARCHAR(20) NOT NULL DEFAULT 'L-D'
);
```

#### `registros_arribo`
```sql
CREATE TABLE registros_arribo (
    id                      SERIAL PRIMARY KEY,
    id_parada               INT         NOT NULL REFERENCES paradas(id),
    id_ruta                 INT         NOT NULL REFERENCES rutas(id),
    fecha_hora_programada   TIMESTAMPTZ NOT NULL,
    fecha_hora_real_arribo  TIMESTAMPTZ,
    fecha_hora_real_salida  TIMESTAMPTZ,
    aforo                   INT         NOT NULL DEFAULT 0,
    retraso_min             NUMERIC(6,2) GENERATED ALWAYS AS
                            (EXTRACT(EPOCH FROM (fecha_hora_real_arribo - fecha_hora_programada)) / 60) STORED
);
```

#### `incidencias`
```sql
CREATE TABLE incidencias (
    id           SERIAL PRIMARY KEY,
    id_ruta      INT          NOT NULL REFERENCES rutas(id),
    id_parada    INT          REFERENCES paradas(id),
    tipo         VARCHAR(50)  NOT NULL,
    descripcion  TEXT,
    severidad    VARCHAR(20)  NOT NULL CHECK (severidad IN ('baja','media','alta','critica')),
    activa       BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
```

#### `resumenes_diarios`
```sql
CREATE TABLE resumenes_diarios (
    id                  SERIAL PRIMARY KEY,
    id_ruta             INT         NOT NULL REFERENCES rutas(id),
    fecha               DATE        NOT NULL,
    total_arribos       INT         NOT NULL DEFAULT 0,
    puntualidad_pct     NUMERIC(5,2),
    retraso_promedio    NUMERIC(6,2),
    demanda_total       INT         NOT NULL DEFAULT 0,
    generado_en         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(id_ruta, fecha)
);
```

#### `bitacora_incidencias`
```sql
CREATE TABLE bitacora_incidencias (
    id                   SERIAL PRIMARY KEY,
    operacion            VARCHAR(10)  NOT NULL,
    fecha_hora           TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    usuario_bd           VARCHAR(100) NOT NULL DEFAULT CURRENT_USER,
    id_incidencia        INT          NOT NULL,
    id_ruta              INT,
    descripcion_antes    TEXT,
    descripcion_despues  TEXT
);
```

### NoSQL Document Schemas

#### `rutas_detalle` collection
```json
{
  "_id": "<ruta_id>",
  "nombre": "Metro Línea 1",
  "tipo": "Metro",
  "color_hex": "#E91E63",
  "paradas": [
    {
      "id": 1,
      "nombre": "Observatorio",
      "orden": 1,
      "lat": 19.4019,
      "lon": -99.2113,
      "puntualidad_pct": 87.3,
      "retraso_promedio_min": 2.1
    }
  ],
  "kpis": {
    "puntualidad_pct": 88.5,
    "retraso_promedio_min": 2.4,
    "demanda_total_hoy": 12400
  },
  "etl_meta": {
    "last_run": "2026-12-16T12:00:00Z",
    "records_processed": 240
  }
}
```

#### `agregados_etl` collection
```json
{
  "_id": "<ObjectId>",
  "id_ruta": 1,
  "franja": "Pico AM",
  "demanda_total": 4200,
  "puntualidad_pct": 72.5,
  "retraso_promedio_min": 4.8,
  "fecha_calculo": "2026-12-16"
}
```

#### `etl_runs` collection
```json
{
  "_id": "<ObjectId>",
  "inicio": "2026-12-16T12:00:00Z",
  "fin": "2026-12-16T12:00:45Z",
  "registros_extraidos": 2000,
  "registros_limpios": 1934,
  "registros_cargados_sql": 60,
  "registros_cargados_nosql": 60,
  "estado": "completado"
}
```

---

## Components and Interfaces

### Backend: `core/config.py`

Reads all environment variables using `pydantic-settings`. Exposes a singleton `get_settings()` dependency.

```python
class Settings(BaseSettings):
    DB_ENGINE: str = "postgresql"           # "postgresql" | "sqlserver"
    POSTGRES_HOST: str
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str
    SQLSERVER_CONN_STR: str = ""
    MONGO_URI: str
    ON_TIME_TOLERANCE_MINUTES: float = 3.0
    SEED_SOURCE_FILE: str = ""
```

### Backend: `db/sql_client.py`

Returns an SQLAlchemy engine or raw psycopg2 connection depending on `DB_ENGINE`. Provides `get_sql_conn()` as a FastAPI dependency that yields a connection and closes it after the request.

### Backend: `db/nosql_client.py`

Returns a pymongo `MongoClient` or an Azure Cosmos DB Mongo API client. Provides `get_nosql_db()` as a FastAPI dependency.

### Backend Repository Layer

Each repository module exposes functions that accept a database connection and return plain Python dicts or Pydantic model instances. Stored procedures are called by name; no ORM query building in repositories for SQL objects.

```python
# Example: arrival_repo.py
def create_arrival(conn, payload: ArrivalCreate) -> dict:
    """Calls sp_registrar_arribo and returns the inserted record."""
    ...

def list_arrivals(conn, id_ruta: int | None, fecha: date | None,
                  page: int, page_size: int) -> list[dict]:
    ...
```

### Backend Service Layer

Services orchestrate one or more repository calls and contain all business logic (e.g., determining whether to write to SQL, NoSQL, or both; composing a combined response).

### API Response Envelope

All list endpoints return:
```json
{
  "data": [...],
  "total": 120,
  "page": 1,
  "page_size": 20
}
```

All single-resource endpoints return the resource directly. Errors return:
```json
{
  "detail": "Human-readable message",
  "field_errors": [...]   // only on 422
}
```

### Frontend: `theme.js`

Creates and exports a single MUI theme with the following token overrides:

| Token | Value |
|---|---|
| `palette.background.default` | `#F1F5F9` |
| `palette.primary.main` | `#2563EB` |
| `palette.primary.dark` | `#0F172A` |
| `palette.success.main` | `#10B981` |
| `palette.warning.main` | `#F59E0B` |
| `palette.error.main` | `#EF4444` |
| `palette.info.main` | `#06B6D4` |
| `components.MuiCard.defaultProps.elevation` | `0` |
| `components.MuiCard.styleOverrides.root.border` | `1px solid #E2E8F0` |

### Frontend: `utils/resolveIcon.js`

```javascript
// Enumerates every icon used in the app as a direct import.
// Components call resolveIcon('Dashboard') instead of importing
// from the barrel to avoid Vite bundling all 7 000+ MUI icons.
import DashboardIcon from '@mui/icons-material/Dashboard';
import MapIcon       from '@mui/icons-material/Map';
// ... etc.

const icons = { Dashboard: DashboardIcon, Map: MapIcon, ... };
export default function resolveIcon(name) {
  return icons[name] ?? icons['HelpOutline'];
}
```

### Frontend: Vite Proxy Config (`vite.config.js`)

```javascript
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': { target: 'http://localhost:8000', changeOrigin: true }
    }
  }
});
```

---

## SQL Server-Side Objects

### Views

**`vw_puntualidad_ruta`** — Joins `rutas` with `registros_arribo` to compute per-route puntualidad using `fn_calcular_retraso_min` and `ON_TIME_TOLERANCE_MINUTES`. Returns `id_ruta`, `nombre_ruta`, `total_arribos`, `arribos_a_tiempo`, `puntualidad_pct`.

**`vw_demanda_horaria`** — Groups `registros_arribo` by route and time band (derived by extracting the hour from `fecha_hora_real_arribo` and mapping to a named franja). Returns `id_ruta`, `franja_horaria`, `demanda_total`.

**`vw_resumen_incidencias`** — Joins `rutas` with `incidencias` to aggregate counts. Returns `id_ruta`, `nombre_ruta`, `total_incidencias`, `incidencias_criticas` (where `severidad = 'critica'`), `ultima_incidencia`.

### Functions

**`fn_calcular_retraso_min(hora_programada TIMESTAMPTZ, hora_real TIMESTAMPTZ) RETURNS NUMERIC`** — Returns `EXTRACT(EPOCH FROM (hora_real - hora_programada)) / 60`. Returns NULL when either argument is NULL.

**`fn_clasificar_puntualidad(retraso_min NUMERIC) RETURNS VARCHAR`** — Returns `'A Tiempo'` if `retraso_min <= 3`, `'Retraso Leve'` if `<= 10`, `'Retraso Crítico'` otherwise.

### Stored Procedures

**`sp_registrar_arribo`** — Inserts one row into `registros_arribo` after calling `fn_calcular_retraso_min`. Returns the new `id`. Raises an error if the computed `retraso_min` triggers the aforo or future-date constraint.

**`sp_generar_resumen_diario(p_fecha DATE)`** — Aggregates `registros_arribo` for `p_fecha` grouped by `id_ruta` and upserts into `resumenes_diarios`. Designed to run after midnight.

**`sp_consultar_reporte_maestro_detalle(p_id_ruta INT DEFAULT NULL)`** — Returns a two-recordset result: (1) master rows from `vw_puntualidad_ruta`, optionally filtered by `p_id_ruta`; (2) detail rows with stops, schedules, and the three most recent incidents per route.

### Triggers

**`trg_audit_incidencias_insert`** — `AFTER INSERT ON incidencias FOR EACH ROW` — writes an `'INSERT'` row to `bitacora_incidencias`.

**`trg_audit_incidencias_update`** — `AFTER UPDATE ON incidencias FOR EACH ROW` — writes an `'UPDATE'` row capturing OLD and NEW `descripcion`.

**`trg_validate_arribo_aforo`** — `BEFORE INSERT ON registros_arribo FOR EACH ROW` — queries `paradas.capacidad_maxima` and raises an exception if `NEW.aforo > capacidad_maxima`.

**`trg_validate_arribo_fecha`** — `BEFORE INSERT ON registros_arribo FOR EACH ROW` — raises an exception if `NEW.fecha_hora_real_arribo > NOW() + INTERVAL '24 hours'`.

> **Note:** PostgreSQL implements these as `CREATE OR REPLACE FUNCTION` returning `TRIGGER` plus a `CREATE TRIGGER` statement. The SQL scripts in `database/sql/` are written for PostgreSQL syntax; a commented SQL Server equivalent is provided for each object.

---

## ETL Pipeline Design

### Stages

```
Extract → Transform → Load SQL → Load NoSQL → Log run metadata
```

**Extract:** `SELECT * FROM registros_arribo JOIN paradas JOIN rutas` using psycopg2 into a Pandas DataFrame.

**Transform:**
1. Drop rows where `fecha_hora_real_arribo IS NULL`.
2. Compute `retraso_min = (fecha_hora_real_arribo - fecha_hora_programada).dt.total_seconds() / 60`.
3. Assign `franja_horaria` by mapping the hour of `fecha_hora_real_arribo` to a named band.
4. Remove outliers per (route, franja) group using IQR: exclude rows where `retraso_min < Q1 - 1.5*IQR` or `> Q3 + 1.5*IQR`.
5. Compute per-group aggregates: `puntualidad_pct`, `retraso_promedio_min`, `demanda_total`.

**Load SQL:** Calls `sp_generar_resumen_diario` or bulk-upserts into `resumenes_diarios`.

**Load NoSQL:** Upserts `agregados_etl` documents and updates `kpis` sub-documents in `rutas_detalle`. Inserts a new `etl_runs` document.

### Franja Horaria Mapping

| Hour range | Franja |
|---|---|
| 00–04 | Madrugada |
| 05–06 | Valle Temprano |
| 07–09 | Pico AM |
| 10–16 | Intermedia |
| 17–20 | Pico PM |
| 21–23 | Nocturna |

---

## Frontend Page Designs

### Executive Dashboard

```
┌──────────────────────────────────────────────────────────┐
│  KPI Cards (4): Puntualidad % · Pasajeros · Rutas · Inc  │
├─────────────────────────┬────────────────────────────────┤
│  Demand Bar (Franja)    │  Puntualidad Horizontal Bar    │
├─────────────────────────┴────────────────────────────────┤
│  ETL Summary Card (last run · records · Run ETL button)  │
└──────────────────────────────────────────────────────────┘
```

### Interactive Map

```
┌────────────────────────────────────────────┬────────────┐
│                                            │  Filters   │
│         Leaflet Map (OSM tiles)            │  Route ▼   │
│   Polylines per route · Stop markers       │  Status ⊙  │
│                                            │            │
└────────────────────────────────────────────┴────────────┘
```

### Master-Detail Reports

```
┌──────────────────────────────────────────────────────────┐
│  Search input                       [Export CSV] [Print] │
├──────────────────────────────────────────────────────────┤
│  Route ▼ · Total Stops · Puntualidad% · Delay · Inc      │
│  ► Metro L1  │  22  │  88%  │  2.4 min  │  3            │
│    ▼ Stops/Schedules/Incidents (expanded)                │
│  ► Metrobús L4 │ ...                                     │
└──────────────────────────────────────────────────────────┘
```

### Monitor / CRUD

```
┌──────────────────────────────────────────────────────────┐
│  [+ New Incident]                                        │
├──────────────────────────────────────────────────────────┤
│  Route · Stop · Type · Severity · Description · Actions  │
│  Metro L1 · Sta.Anita · Mecánico · Alta · ... · ✏️🗑️     │
├──────────────────────────────────────────────────────────┤
│  ETL Metadata Panel: last run · records · status         │
└──────────────────────────────────────────────────────────┘
```

---

## Error Handling

| Scenario | Behavior |
|---|---|
| DB connection fails at startup | Backend logs error and sets `/health` status to `error`; app starts but endpoints return 503. |
| SQL constraint violation (aforo/fecha) | Repository catches DB exception, service translates to `HTTPException(400)` with a descriptive message. |
| NoSQL write failure | Logged as a warning; SQL write is not rolled back (eventual consistency accepted for aggregates). |
| Pydantic validation failure | FastAPI returns 422 automatically with field-level details. |
| Resource not found | Repository returns `None`; service raises `HTTPException(404)`. |
| ETL run crashes mid-way | The exception is caught, the `etl_runs` document is updated with `estado: 'error'` and the traceback, and the run is logged. |
| Frontend render error | `ErrorBoundary` catches it and shows a styled fallback with a reload button. |
| `/health` returns error | Frontend sets the corresponding status indicator to red; no navigation is blocked. |

---

## Testing Strategy

Since this is a data-platform project with predominantly CRUD endpoints, SQL object behavior, and UI rendering, property-based testing is not the best fit. The recommended test strategy per layer is:

**Backend unit tests (pytest):**
- One test per service function using mocked repositories.
- Test all 422 scenarios (missing fields, out-of-range values).
- Test 404 path (repository returns None → service raises HTTPException).

**Backend integration tests (pytest + testcontainers or docker-compose test profile):**
- Spin up real PostgreSQL and MongoDB containers.
- Run SQL scripts, then test each stored procedure, view, and function directly.
- Test each API endpoint end-to-end (create → read → update → delete for incidents).
- Test trigger behavior: insert incident → verify `bitacora_incidencias` row; insert arribo with `aforo > capacidad_maxima` → verify error.

**ETL tests (pytest):**
- Load a known fixture DataFrame, run the transform step, assert output metrics match hand-calculated values.
- Assert rows with NULL `fecha_hora_real_arribo` are dropped.
- Assert IQR outlier removal produces expected row count on a known dataset.

**Frontend tests (Vitest + React Testing Library):**
- KPI Card renders correct value and color given props.
- `resolveIcon` returns a fallback for unknown icon names.
- `ErrorBoundary` renders fallback when child throws.
- CSV export produces a BOM header and correct column names.

**Manual / smoke tests:**
- `docker compose up --build` → all services healthy.
- Seed script runs without errors on a fresh database.
- Each frontend page loads and displays data.
- ETL run triggered from the Monitor page completes and refreshes the Dashboard.

---

## Azure Deployment Guide (Optional)

| Component | Azure Service | Notes |
|---|---|---|
| PostgreSQL | Azure Database for PostgreSQL Flexible Server | Set `POSTGRES_*` env vars; disable SSL enforcement for dev or add `?sslmode=require`. |
| MongoDB | Azure Cosmos DB for MongoDB (vCore or RU) | Set `MONGO_URI` to the Cosmos connection string. |
| Backend | Azure Container Apps or App Service (Linux container) | Push backend image to Azure Container Registry; expose port 8000. |
| Frontend | Azure Static Web Apps | Run `npm run build` and deploy the `dist/` folder; configure API proxy rules. |

The `.env.example` includes commented-out Azure connection string templates for each service.

---

## Correctness Properties

The behaviors below are well-suited to example-based and integration testing rather than property-based testing, because they involve SQL constraint enforcement, deterministic aggregations over fixed fixtures, and UI rendering logic. Each property is stated as a universal invariant for clarity and test-derivation purposes.

### Property 1: Delay Calculation Correctness

For every pair `(hora_programada, hora_real)` where both values are non-NULL, `fn_calcular_retraso_min` must return a value equal to `(hora_real - hora_programada)` expressed in minutes to two decimal places, and must return NULL when either argument is NULL.

**Validates: Requirements 4.4**

### Property 2: Puntualidad Classification Completeness

For every possible numeric `retraso_min` value, `fn_clasificar_puntualidad` must return exactly one of `'A Tiempo'`, `'Retraso Leve'`, or `'Retraso Crítico'`. The classification must be consistent with the thresholds: ≤ 3 min → A Tiempo, 3 < x ≤ 10 → Retraso Leve, > 10 → Retraso Crítico.

**Validates: Requirements 4.5**

### Property 3: Aforo Constraint Enforcement

For any INSERT into `registros_arribo` where `aforo > paradas.capacidad_maxima` for the referenced stop, the database must reject the insert and leave the table unchanged.

**Validates: Requirements 4.11**

### Property 4: Future-Date Constraint Enforcement

For any INSERT into `registros_arribo` where `fecha_hora_real_arribo > NOW() + INTERVAL '24 hours'`, the database must reject the insert and leave the table unchanged.

**Validates: Requirements 4.12**

### Property 5: Audit Log Completeness

For every INSERT into `incidencias`, exactly one row must be added to `bitacora_incidencias` with `operacion = 'INSERT'`. For every UPDATE on `incidencias`, exactly one row must be added with `operacion = 'UPDATE'`, capturing both old and new `descripcion`.

**Validates: Requirements 4.9, 4.10**

### Property 6: ETL Puntualidad Calculation Correctness

Given a fixture DataFrame with known `retraso_min` values and a known `ON_TIME_TOLERANCE_MINUTES`, the ETL transform step must produce `puntualidad_pct` equal to `(count of rows where retraso_min <= tolerance) / (total non-outlier rows) * 100`, computed independently per (route, franja) group.

**Validates: Requirements 5.4**

### Property 7: ETL Null-Row Removal

Given a fixture DataFrame where a known number of rows have `fecha_hora_real_arribo IS NULL`, the transform step must produce an output DataFrame with exactly that many fewer rows than the input.

**Validates: Requirements 5.2**

### Property 8: CSV Export Encoding

The CSV export function must produce a byte stream whose first three bytes are the UTF-8 BOM (`EF BB BF`) and whose column headers match the visible table columns in the same order.

**Validates: Requirements 10.4**

### Property 9: resolveIcon Fallback

For any string not present in the icon registry, `resolveIcon` must return the `HelpOutline` icon component rather than `undefined` or throwing an error.

**Validates: Requirements 7.3**

### Property 10: Health Endpoint Accuracy

The `/health` endpoint must return `"sql": "connected"` if and only if a test query (`SELECT 1`) against the SQL DB succeeds, and `"nosql": "connected"` if and only if a ping against the NoSQL DB succeeds.

**Validates: Requirements 6.6**
