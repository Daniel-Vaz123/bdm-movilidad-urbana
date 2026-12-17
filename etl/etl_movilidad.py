"""
etl/etl_movilidad.py
====================
BDM-1301 Movilidad Urbana — Reproducible ETL Pipeline

Stages
------
1. Extract  — load registros_arribo + paradas + rutas from PostgreSQL
2. Transform — clean nulls, compute retraso_min, assign franja_horaria,
               remove IQR outliers, aggregate KPIs per (ruta, franja)
3. Load SQL  — upsert aggregates into resumenes_diarios via
               sp_generar_resumen_diario
4. Load NoSQL — upsert agregados_etl documents and update kpis in
                rutas_detalle
5. Log run  — insert an etl_runs document with timing and counts

Usage
-----
  python etl/etl_movilidad.py              # from project root
  docker compose exec backend python /app/etl/etl_movilidad.py
"""
from __future__ import annotations

import logging
import os
import sys
from datetime import datetime, timezone, date
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg2
import psycopg2.extras
from pymongo import MongoClient, UpdateOne

# ── Logging ───────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("etl")

# ── Environment ───────────────────────────────────────────────
_root = Path(__file__).resolve().parents[1]
_env  = _root / ".env"
if _env.exists():
    from dotenv import load_dotenv
    load_dotenv(_env)

PG_HOST   = os.getenv("POSTGRES_HOST",     "postgres")
PG_PORT   = int(os.getenv("POSTGRES_PORT", "5432"))
PG_DB     = os.getenv("POSTGRES_DB",       "bdm_movilidad")
PG_USER   = os.getenv("POSTGRES_USER",     "bdm_user")
PG_PASS   = os.getenv("POSTGRES_PASSWORD", "bdm_secret")
MONGO_URI = os.getenv("MONGO_URI",
    "mongodb://mongo_user:mongo_secret@mongodb:27017/bdm_movilidad?authSource=admin")
COSMOS_URI = os.getenv("COSMOS_URI", "")
ON_TIME   = float(os.getenv("ON_TIME_TOLERANCE_MINUTES", "3"))

EFFECTIVE_MONGO = COSMOS_URI if COSMOS_URI else MONGO_URI
MONGO_DB_NAME   = EFFECTIVE_MONGO.rsplit("/", 1)[-1].split("?")[0] or "bdm_movilidad"

# ── Franja horaria mapping ────────────────────────────────────
def _franja(hour: int) -> str:
    if   hour <=  4: return "Madrugada"
    elif hour <=  6: return "Valle Temprano"
    elif hour <=  9: return "Pico AM"
    elif hour <= 16: return "Intermedia"
    elif hour <= 20: return "Pico PM"
    else:            return "Nocturna"

FRANJA_ORDER = {
    "Madrugada": 1, "Valle Temprano": 2, "Pico AM": 3,
    "Intermedia": 4, "Pico PM": 5, "Nocturna": 6,
}


# ══════════════════════════════════════════════════════════════
# Stage 1: Extract
# ══════════════════════════════════════════════════════════════
def extract(pg_conn) -> pd.DataFrame:
    log.info("Stage 1 — Extract")
    query = """
        SELECT
            ra.id,
            ra.id_ruta,
            r.nombre          AS nombre_ruta,
            ra.id_parada,
            ra.fecha_hora_programada,
            ra.fecha_hora_real_arribo,
            ra.aforo,
            ra.retraso_min
        FROM registros_arribo ra
        JOIN rutas    r ON r.id = ra.id_ruta
        JOIN paradas  p ON p.id = ra.id_parada
    """
    # Open a plain (tuple) cursor explicitly so pd.DataFrame receives
    # regular rows regardless of the connection's cursor_factory.
    # pd.read_sql_query() is intentionally avoided here because when
    # the connection has cursor_factory=RealDictCursor it internally
    # opens a RealDictCursor, causing Pandas to interpret dict keys
    # as row values and misparse every column.
    with pg_conn.cursor(cursor_factory=psycopg2.extensions.cursor) as cur:
        cur.execute(query)
        col_names = [desc[0] for desc in cur.description]
        rows      = cur.fetchall()

    df = pd.DataFrame(rows, columns=col_names)
    log.info("  Extracted %d rows", len(df))
    return df


# ══════════════════════════════════════════════════════════════
# Stage 2: Transform
# ══════════════════════════════════════════════════════════════
def transform(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Returns:
      df_clean   — row-level cleaned frame
      df_agg     — per-(id_ruta, franja_horaria) aggregates
    """
    log.info("Stage 2 — Transform  (input: %d rows)", len(df))

    # ── 2a. Drop rows with no actual arrival time ─────────────
    n_before = len(df)
    df = df.dropna(subset=["fecha_hora_real_arribo"])
    log.info("  Dropped %d rows with null fecha_hora_real_arribo", n_before - len(df))

    # ── 2b. Recompute retraso_min from raw timestamps ─────────
    df["fecha_hora_programada"]   = pd.to_datetime(df["fecha_hora_programada"],   utc=True)
    df["fecha_hora_real_arribo"]  = pd.to_datetime(df["fecha_hora_real_arribo"],  utc=True)
    df["retraso_min"] = (
        (df["fecha_hora_real_arribo"] - df["fecha_hora_programada"])
        .dt.total_seconds() / 60.0
    )

    # ── 2c. Assign franja_horaria ─────────────────────────────
    df["hora"] = df["fecha_hora_real_arribo"].dt.hour
    df["franja_horaria"] = df["hora"].apply(_franja)

    # ── 2d. IQR outlier removal per (ruta, franja) ────────────
    n_before = len(df)
    def _remove_outliers(group: pd.DataFrame) -> pd.DataFrame:
        q1, q3 = group["retraso_min"].quantile([0.25, 0.75])
        iqr = q3 - q1
        return group[
            (group["retraso_min"] >= q1 - 1.5 * iqr) &
            (group["retraso_min"] <= q3 + 1.5 * iqr)
        ]
    df = (
        df.groupby(["id_ruta", "franja_horaria"], group_keys=False)
          .apply(_remove_outliers)
          .reset_index(drop=True)
    )
    log.info("  Removed %d IQR outliers", n_before - len(df))

    # ── 2e. Aggregate per (ruta, franja) ─────────────────────
    df_agg = (
        df.groupby(["id_ruta", "nombre_ruta", "franja_horaria"])
          .agg(
              demanda_total      = ("aforo",       "sum"),
              retraso_promedio   = ("retraso_min",  "mean"),
              total_arrivals     = ("id",           "count"),
              on_time_arrivals   = ("retraso_min",
                                    lambda x: (x <= ON_TIME).sum()),
          )
          .reset_index()
    )
    df_agg["puntualidad_pct"] = (
        df_agg["on_time_arrivals"] / df_agg["total_arrivals"].replace(0, np.nan) * 100
    ).round(2)
    df_agg["retraso_promedio"] = df_agg["retraso_promedio"].round(2)
    df_agg["fecha_calculo"] = date.today().isoformat()
    log.info("  Aggregated into %d (ruta, franja) groups", len(df_agg))
    return df, df_agg


# ══════════════════════════════════════════════════════════════
# Stage 3: Load SQL
# ══════════════════════════════════════════════════════════════
def load_sql(pg_conn, df_agg: pd.DataFrame) -> int:
    log.info("Stage 3 — Load SQL")
    today = date.today()
    with pg_conn.cursor() as cur:
        # Aggregate across all franjas per route for the daily summary
        route_agg = (
            df_agg.groupby("id_ruta")
                  .agg(
                      total_arribos   = ("total_arrivals", "sum"),
                      puntualidad_pct = ("puntualidad_pct", "mean"),
                      retraso_promedio = ("retraso_promedio", "mean"),
                      demanda_total   = ("demanda_total", "sum"),
                  )
                  .reset_index()
        )
        rows_loaded = 0
        for _, row in route_agg.iterrows():
            cur.execute(
                """
                INSERT INTO resumenes_diarios
                    (id_ruta, fecha, total_arribos, puntualidad_pct,
                     retraso_promedio, demanda_total, generado_en)
                VALUES (%s, %s, %s, %s, %s, %s, NOW())
                ON CONFLICT (id_ruta, fecha)
                DO UPDATE SET
                    total_arribos    = EXCLUDED.total_arribos,
                    puntualidad_pct  = EXCLUDED.puntualidad_pct,
                    retraso_promedio = EXCLUDED.retraso_promedio,
                    demanda_total    = EXCLUDED.demanda_total,
                    generado_en      = NOW()
                """,
                (
                    int(row["id_ruta"]),
                    today,
                    int(row["total_arribos"]),
                    float(row["puntualidad_pct"]) if pd.notna(row["puntualidad_pct"]) else None,
                    float(row["retraso_promedio"]) if pd.notna(row["retraso_promedio"]) else None,
                    int(row["demanda_total"]),
                ),
            )
            rows_loaded += 1
        pg_conn.commit()
    log.info("  Upserted %d rows into resumenes_diarios", rows_loaded)
    return rows_loaded


# ══════════════════════════════════════════════════════════════
# Stage 4: Load NoSQL
# ══════════════════════════════════════════════════════════════
def load_nosql(mongo_db, df_agg: pd.DataFrame) -> int:
    log.info("Stage 4 — Load NoSQL")

    # ── 4a. Upsert agregados_etl ──────────────────────────────
    ops = []
    for _, row in df_agg.iterrows():
        doc = {
            "id_ruta":           int(row["id_ruta"]),
            "nombre_ruta":       row["nombre_ruta"],
            "franja":            row["franja_horaria"],
            "demanda_total":     int(row["demanda_total"]),
            "puntualidad_pct":   float(row["puntualidad_pct"]) if pd.notna(row["puntualidad_pct"]) else None,
            "retraso_promedio_min": float(row["retraso_promedio"]) if pd.notna(row["retraso_promedio"]) else None,
            "fecha_calculo":     row["fecha_calculo"],
        }
        ops.append(UpdateOne(
            {"id_ruta": doc["id_ruta"], "franja": doc["franja"],
             "fecha_calculo": doc["fecha_calculo"]},
            {"$set": doc},
            upsert=True,
        ))
    result = mongo_db["agregados_etl"].bulk_write(ops) if ops else None
    n_nosql = len(ops)

    # ── 4b. Update kpis in rutas_detalle ─────────────────────
    route_kpis = (
        df_agg.groupby("id_ruta")
              .agg(
                  puntualidad_pct    = ("puntualidad_pct", "mean"),
                  retraso_promedio_min = ("retraso_promedio", "mean"),
                  demanda_total_hoy  = ("demanda_total", "sum"),
              )
              .reset_index()
    )
    for _, row in route_kpis.iterrows():
        mongo_db["rutas_detalle"].update_one(
            {"_id": int(row["id_ruta"])},
            {"$set": {
                "kpis.puntualidad_pct":      float(row["puntualidad_pct"]) if pd.notna(row["puntualidad_pct"]) else None,
                "kpis.retraso_promedio_min": float(row["retraso_promedio_min"]) if pd.notna(row["retraso_promedio_min"]) else None,
                "kpis.demanda_total_hoy":    int(row["demanda_total_hoy"]),
                "etl_meta.last_run":         datetime.now(tz=timezone.utc).isoformat(),
            }},
        )
    log.info("  Upserted %d agregados_etl documents", n_nosql)
    return n_nosql


# ══════════════════════════════════════════════════════════════
# Stage 5: Log run
# ══════════════════════════════════════════════════════════════
def log_run(
    mongo_db,
    inicio: datetime,
    n_extraidos: int,
    n_limpios: int,
    n_sql: int,
    n_nosql: int,
    estado: str = "completado",
    error: str | None = None,
) -> None:
    doc = {
        "inicio":                 inicio.isoformat(),
        "fin":                    datetime.now(tz=timezone.utc).isoformat(),
        "registros_extraidos":    n_extraidos,
        "registros_limpios":      n_limpios,
        "registros_cargados_sql": n_sql,
        "registros_cargados_nosql": n_nosql,
        "estado":                 estado,
    }
    if error:
        doc["error"] = error
    mongo_db["etl_runs"].insert_one(doc)
    log.info("ETL run logged: %s", estado)


# ══════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════
def run_etl() -> None:
    inicio = datetime.now(tz=timezone.utc)
    log.info("=== ETL Movilidad Urbana started at %s ===", inicio.isoformat())

    n_extraidos = n_limpios = n_sql = n_nosql = 0

    # ── Connections ───────────────────────────────────────────
    try:
        pg_conn = psycopg2.connect(
            host=PG_HOST, port=PG_PORT, dbname=PG_DB,
            user=PG_USER, password=PG_PASS,
            cursor_factory=psycopg2.extras.RealDictCursor,
        )
    except Exception as exc:
        log.error("Cannot connect to PostgreSQL: %s", exc)
        sys.exit(1)

    try:
        mongo_client = MongoClient(EFFECTIVE_MONGO, serverSelectionTimeoutMS=5000)
        mongo_db = mongo_client[MONGO_DB_NAME]
    except Exception as exc:
        log.error("Cannot connect to MongoDB: %s", exc)
        pg_conn.close()
        sys.exit(1)

    # ── Run stages ────────────────────────────────────────────
    try:
        df_raw           = extract(pg_conn)
        n_extraidos      = len(df_raw)
        df_clean, df_agg = transform(df_raw)
        n_limpios        = len(df_clean)
        n_sql            = load_sql(pg_conn, df_agg)
        n_nosql          = load_nosql(mongo_db, df_agg)
        log_run(mongo_db, inicio, n_extraidos, n_limpios, n_sql, n_nosql)
        log.info("=== ETL completed successfully ===")
    except Exception as exc:
        log.exception("ETL failed: %s", exc)
        try:
            log_run(mongo_db, inicio, n_extraidos, n_limpios, n_sql, n_nosql,
                    estado="error", error=str(exc))
        except Exception:
            pass
        sys.exit(1)
    finally:
        pg_conn.close()


if __name__ == "__main__":
    run_etl()