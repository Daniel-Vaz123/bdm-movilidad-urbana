"""
backend/app/main.py
-------------------
FastAPI application factory.
  - CORS fully open (supports single-tunnel dev on port 5173)
  - All routers mounted under /api
  - /health endpoint probes both databases
  - Swagger UI at /docs, ReDoc at /redoc
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.db.sql_client import probe_sql
from app.db.nosql_client import probe_nosql
from app.routers import routes, stops, arrivals, incidents, dashboard, reports, etl

# ── App instance ──────────────────────────────────────────────
app = FastAPI(
    title="BDM-1301 Movilidad Urbana API",
    description=(
        "Plataforma de datos de transporte público para la ZMVM. "
        "Equipo 08 · Ciclo 2026-2."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS (open — required for single Vite tunnel) ─────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────
API = "/api"
app.include_router(routes.router,    prefix=API)
app.include_router(stops.router,     prefix=API)
app.include_router(arrivals.router,  prefix=API)
app.include_router(incidents.router, prefix=API)
app.include_router(dashboard.router, prefix=API)
app.include_router(reports.router,   prefix=API)
app.include_router(etl.router,       prefix=API)

# ── Health endpoint ───────────────────────────────────────────
@app.get("/health", tags=["health"], summary="Probe SQL and NoSQL connections")
def health_check():
    sql_status   = probe_sql()
    nosql_status = probe_nosql()
    overall = "ok" if (sql_status == "connected" and nosql_status == "connected") else "degraded"
    return JSONResponse(
        content={"status": overall, "sql": sql_status, "nosql": nosql_status},
        status_code=200,   # always 200 so the frontend can read the detail
    )

# ── Root redirect ─────────────────────────────────────────────
@app.get("/", include_in_schema=False)
def root():
    return JSONResponse({"message": "BDM-1301 API — ver /docs"})