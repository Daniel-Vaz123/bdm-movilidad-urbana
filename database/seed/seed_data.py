"""
BDM-1301 Movilidad Urbana — Initial Data Seed Script
=====================================================
Loads semi-realistic ZMVM transit data into PostgreSQL and MongoDB.

Usage
-----
  docker compose exec backend python /app/database/seed/seed_data.py
  python database/seed/seed_data.py          # from project root

Idempotency
-----------
  Checks whether rutas already has rows before inserting.
  If data exists the seed is skipped — no duplicates, no error.
  A failed previous run rolls back automatically (psycopg2 context
  manager), so re-running on a clean DB always works.
"""

from __future__ import annotations

import csv
import logging
import os
import random
import sys
from datetime import datetime, timedelta, timezone, time
from pathlib import Path
from typing import Any

import psycopg2
import psycopg2.extras
from pymongo import MongoClient, UpdateOne

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger(__name__)

# ── Load environment ──────────────────────────────────────────────────────────
_project_root = Path(__file__).resolve().parents[2]
_env_file     = _project_root / ".env"

if _env_file.exists():
    from dotenv import load_dotenv
    load_dotenv(_env_file)
    log.info("Loaded .env from %s", _env_file)
else:
    log.warning(".env not found at %s — relying on shell environment.", _env_file)

# ── Settings ──────────────────────────────────────────────────────────────────
PG_HOST          = os.getenv("POSTGRES_HOST",     "postgres")
PG_PORT          = int(os.getenv("POSTGRES_PORT", "5432"))
PG_DB            = os.getenv("POSTGRES_DB",       "bdm_movilidad")
PG_USER          = os.getenv("POSTGRES_USER",     "bdm_user")
PG_PASS          = os.getenv("POSTGRES_PASSWORD", "bdm_secret")
MONGO_URI        = os.getenv(
    "MONGO_URI",
    "mongodb://mongo_user:mongo_secret@mongodb:27017/bdm_movilidad?authSource=admin",
)
SEED_SOURCE_FILE = os.getenv("SEED_SOURCE_FILE", "")
RANDOM_SEED      = 42

random.seed(RANDOM_SEED)

# ── CDMX built-in route / stop data ──────────────────────────────────────────
# Each parada entry: (nombre, latitud, longitud)

ROUTES_BUILTIN: list[dict[str, Any]] = [
    {
        "nombre": "Metro Línea 1",
        "tipo": "Metro",
        "color_hex": "#E91E63",
        "paradas": [
            ("Observatorio",           19.401857, -99.211384),
            ("Tacubaya",               19.402498, -99.197878),
            ("Juanacatlán",            19.403672, -99.188031),
            ("Chapultepec",            19.420631, -99.181267),
            ("Sevilla",                19.421843, -99.172003),
            ("Insurgentes",            19.421611, -99.161803),
            ("Cuauhtémoc",             19.422052, -99.153267),
            ("Balderas",               19.426180, -99.148148),
            ("Salto del Agua",         19.426072, -99.141833),
            ("Isabel la Católica",     19.428136, -99.136048),
            ("Pino Suárez",            19.426151, -99.130569),
            ("Merced",                 19.425819, -99.123068),
            ("Candelaria",             19.429120, -99.113940),
            ("San Lázaro",             19.431476, -99.108019),
            ("Moctezuma",              19.429997, -99.093849),
            ("Balbuena",               19.425906, -99.083898),
            ("Boulevard Puerto Aéreo", 19.423782, -99.076014),
            ("Gómez Farías",           19.422527, -99.069050),
            ("Zaragoza",               19.420982, -99.059989),
            ("Pantitlán",              19.415272, -99.044945),
        ],
    },
    {
        "nombre": "Metro Línea 2",
        "tipo": "Metro",
        "color_hex": "#00BCD4",
        "paradas": [
            ("Cuatro Caminos",   19.470474, -99.191345),
            ("Panteones",        19.467345, -99.183672),
            ("Tacuba",           19.456239, -99.179876),
            ("Cuitláhuac",       19.449872, -99.172345),
            ("Popotla",          19.443589, -99.168231),
            ("Colegio Militar",  19.437218, -99.161654),
            ("Normal",           19.432897, -99.157823),
            ("San Cosme",        19.430456, -99.153987),
            ("Revolución",       19.428789, -99.150234),
            ("Hidalgo",          19.437912, -99.144321),
            ("Bellas Artes",     19.435678, -99.140897),
            ("Allende",          19.433891, -99.137654),
            ("Zócalo",           19.432567, -99.133421),
            ("Pino Suárez L2",   19.426151, -99.130569),
            ("San Antonio Abad", 19.418234, -99.129876),
            ("Chabacano",        19.413456, -99.130234),
            ("Viaducto",         19.408789, -99.133456),
            ("Xola",             19.403234, -99.136789),
            ("Villa de Cortés",  19.398456, -99.140123),
            ("Nativitas",        19.393789, -99.143456),
            ("Portales",         19.389123, -99.146789),
            ("Ermita",           19.381456, -99.150123),
        ],
    },
    {
        "nombre": "Metro Línea 3",
        "tipo": "Metro",
        "color_hex": "#4CAF50",
        "paradas": [
            ("Indios Verdes",    19.503456, -99.117789),
            ("Dep. 18 de Marzo", 19.496789, -99.117456),
            ("Potrero",          19.490123, -99.117123),
            ("La Raza",          19.483456, -99.133789),
            ("Tlatelolco",       19.452789, -99.140123),
            ("Guerrero",         19.447123, -99.145456),
            ("Hidalgo L3",       19.437912, -99.144321),
            ("Juárez",           19.432456, -99.144789),
            ("Balderas L3",      19.426180, -99.148148),
            ("Niños Héroes",     19.421789, -99.148456),
            ("Hospital General", 19.416123, -99.148789),
            ("Centro Médico",    19.411456, -99.149123),
            ("Etiopía",          19.406789, -99.149456),
            ("Eugenia",          19.401123, -99.149789),
            ("División del Norte", 19.396456, -99.150123),
            ("Zapata",           19.391789, -99.150456),
            ("Coyoacán",         19.350123, -99.154789),
            ("Viveros",          19.343456, -99.157123),
            ("M. Á. de Quevedo", 19.337789, -99.160456),
            ("Copilco",          19.330123, -99.164789),
            ("Universidad",      19.323456, -99.168123),
        ],
    },
    {
        "nombre": "Metrobús Línea 1",
        "tipo": "Metrobús",
        "color_hex": "#FF5722",
        "paradas": [
            ("Indios Verdes MB",  19.503456, -99.117000),
            ("Dep. Oceanía",      19.472345, -99.097654),
            ("Politécnico",       19.498765, -99.142345),
            ("El Caminero",       19.489012, -99.141234),
            ("Misterios",         19.472890, -99.138012),
            ("La Villa/Basílica", 19.481234, -99.117678),
            ("Insurgentes Norte", 19.467567, -99.142890),
            ("Buenavista MB1",    19.455678, -99.144901),
            ("Revolución MB",     19.429012, -99.149678),
            ("Hamburgo",          19.428345, -99.165901),
            ("Insurgentes MB1",   19.421611, -99.161803),
            ("Sonora",            19.413678, -99.163234),
            ("Campeche",          19.406789, -99.164567),
            ("Chilpancingo",      19.400234, -99.166234),
            ("Etiopía MB",        19.406789, -99.149000),
            ("Centro Médico MB",  19.411456, -99.149000),
            ("Lázaro Cárdenas",   19.420000, -99.165000),
            ("Doctor Gálvez",     19.391234, -99.168901),
            ("El Pedregal",       19.380678, -99.171234),
            ("Estadio Azteca",    19.303890, -99.150234),
        ],
    },
    {
        "nombre": "Metrobús Línea 4",
        "tipo": "Metrobús",
        "color_hex": "#9C27B0",
        "paradas": [
            ("Buenavista MB4",  19.455678, -99.144000),
            ("Guerrero MB4",    19.447123, -99.144500),
            ("Garibaldi",       19.443890, -99.137678),
            ("Tepito",          19.443123, -99.123456),
            ("La Merced MB4",   19.424567, -99.121234),
            ("Fray Servando",   19.419456, -99.123901),
            ("Xocongo",         19.414789, -99.123234),
            ("Chabacano MB4",   19.413456, -99.130000),
        ],
    },
    {
        "nombre": "Cablebús Línea 1",
        "tipo": "Cablebús",
        "color_hex": "#FF9800",
        "paradas": [
            ("Cuautepec",       19.531234, -99.123456),
            ("Tlalpexco",       19.525678, -99.120123),
            ("Eje 3 Norte",     19.520123, -99.116789),
            ("Tlaxialtemalco",  19.514567, -99.113456),
            ("Indios Verdes CB", 19.505456, -99.117500),
        ],
    },
    {
        "nombre": "Cablebús Línea 2",
        "tipo": "Cablebús",
        "color_hex": "#795548",
        "paradas": [
            ("Santa Martha",         19.390123, -98.993456),
            ("Constitución de 1917", 19.380456, -98.994789),
            ("Los Pinos",            19.370789, -98.996123),
        ],
    },
    {
        "nombre": "Troncal Eje 8 Sur",
        "tipo": "Troncal",
        "color_hex": "#607D8B",
        "paradas": [
            ("Tasqueña",         19.360234, -99.133456),
            ("Taxqueña Poniente", 19.359678, -99.141234),
            ("Miramontes",       19.355123, -99.149012),
            ("Pericoapa",        19.350456, -99.157789),
            ("Pedregal",         19.342789, -99.165567),
        ],
    },
    {
        "nombre": "RTP Línea Sur",
        "tipo": "RTP",
        "color_hex": "#8BC34A",
        "paradas": [
            ("Metro Universidad", 19.323456, -99.168000),
            ("Insurgentes Sur",   19.340000, -99.165000),
            ("Perisur",           19.300000, -99.195000),
            ("Ajusco",            19.260000, -99.200000),
        ],
    },
    {
        "nombre": "Trolebús Eje 1 Nte.",
        "tipo": "Trolebús",
        "color_hex": "#00BFA5",
        "paradas": [
            ("Buenavista TB",  19.455000, -99.143000),
            ("Guerrero TB",    19.448000, -99.143500),
            ("Garibaldi TB",   19.444000, -99.136000),
            ("Bellas Artes TB", 19.436000, -99.140000),
            ("Zócalo TB",      19.432000, -99.133000),
            ("Pino Suárez TB", 19.425000, -99.130000),
        ],
    },
]


# ── Database connections ───────────────────────────────────────────────────────

def get_pg_conn() -> psycopg2.extensions.connection:
    return psycopg2.connect(
        host=PG_HOST, port=PG_PORT, dbname=PG_DB,
        user=PG_USER, password=PG_PASS,
    )


def get_mongo_db():
    client  = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db_name = MONGO_URI.rsplit("/", 1)[-1].split("?")[0]
    return client[db_name]


# ── Idempotency guard ─────────────────────────────────────────────────────────

def already_seeded(cursor) -> bool:
    """Return True if rutas already has rows (seed was run before)."""
    cursor.execute("SELECT COUNT(*) FROM rutas;")
    count = cursor.fetchone()[0]
    if count > 0:
        log.warning(
            "Tabla `rutas` ya contiene %d filas — seed omitido.", count
        )
        return True
    return False


# ── Load from CSV (optional) ──────────────────────────────────────────────────

def load_routes_from_csv(path: str) -> list[dict[str, Any]]:
    routes: dict[str, dict] = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = row["nombre_ruta"]
            if key not in routes:
                routes[key] = {
                    "nombre":    row["nombre_ruta"],
                    "tipo":      row.get("tipo_ruta", "Troncal"),
                    "color_hex": row.get("color_hex", "#607D8B"),
                    "paradas":   [],
                }
            routes[key]["paradas"].append((
                row["nombre_parada"],
                float(row["latitud"]),
                float(row["longitud"]),
            ))
    log.info("Loaded %d routes from %s", len(routes), path)
    return list(routes.values())


# ── SQL insert helpers ────────────────────────────────────────────────────────

def insert_routes_and_stops(
    cursor, routes_data: list[dict]
) -> tuple[list[int], dict[int, list[int]], dict[int, int]]:
    """
    Insert routes and stops.

    Returns
    -------
    route_ids        : list of inserted route IDs
    stops_by_route   : {route_id: [stop_id, ...]}
    stop_capacity    : {stop_id: capacidad_maxima}
                       Used by insert_arrivals to cap aforo correctly.
    """
    route_ids:     list[int]            = []
    stops_by_route: dict[int, list[int]] = {}
    stop_capacity:  dict[int, int]       = {}   # ← NEW

    for r in routes_data:
        cursor.execute(
            "INSERT INTO rutas (nombre, tipo, color_hex, activa) "
            "VALUES (%s, %s, %s, TRUE) RETURNING id",
            (r["nombre"], r["tipo"], r["color_hex"]),
        )
        ruta_id = cursor.fetchone()[0]
        route_ids.append(ruta_id)
        stops_by_route[ruta_id] = []

        for orden, (nombre_parada, lat, lon) in enumerate(r["paradas"], start=1):
            cap = random.randint(300, 800)
            cursor.execute(
                "INSERT INTO paradas "
                "    (id_ruta, nombre, orden_en_ruta, latitud, longitud, capacidad_maxima) "
                "VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
                (ruta_id, nombre_parada, orden, lat, lon, cap),
            )
            stop_id = cursor.fetchone()[0]
            stops_by_route[ruta_id].append(stop_id)
            stop_capacity[stop_id] = cap   # ← record actual capacity

    total_stops = sum(len(v) for v in stops_by_route.values())
    log.info("Inserted %d routes and %d stops.", len(route_ids), total_stops)
    return route_ids, stops_by_route, stop_capacity


def insert_schedules(cursor, stops_by_route: dict[int, list[int]]) -> None:
    """Generate ~500 schedule rows spread across routes/stops."""
    records: list[tuple] = []
    headway_minutes = 30
    for ruta_id, stop_ids in stops_by_route.items():
        for stop_id in stop_ids:
            current = datetime.combine(datetime.today(), time(5, 0))
            end     = datetime.combine(datetime.today(), time(23, 0))
            while current < end:
                arribo  = current.time()
                salida  = (current + timedelta(minutes=random.randint(1, 3))).time()
                records.append((stop_id, ruta_id, arribo, salida, "L-D"))
                current += timedelta(minutes=headway_minutes)

    if len(records) > 500:
        records = random.sample(records, 500)

    psycopg2.extras.execute_batch(
        cursor,
        "INSERT INTO horarios "
        "    (id_parada, id_ruta, hora_programada_arribo, "
        "     hora_programada_salida, dias_operacion) "
        "VALUES (%s, %s, %s, %s, %s)",
        records,
    )
    log.info("Inserted %d schedule records.", len(records))


def insert_arrivals(
    cursor,
    stops_by_route: dict[int, list[int]],
    stop_capacity:  dict[int, int],       # ← NEW parameter
) -> None:
    """
    Generate 2 000 arrival records with a realistic delay distribution.

    Trigger constraints respected
    ─────────────────────────────
    trg_validate_arribo_aforo
        aforo is capped to min(generated_value, stop.capacidad_maxima - 1)
        so it can never equal or exceed the stop's capacity.

    trg_validate_arribo_fecha
        Only fecha_hora_real_arribo is checked by the trigger (not salida).
        We ensure real_arribo <= now - 1 min (safe margin).
        real_salida is also kept <= now to be tidy, though the trigger
        does not inspect it.
    """
    now = datetime.now(tz=timezone.utc)
    # Hard ceiling for real_arribo: 1 minute before now (never in future)
    arribo_ceiling = now - timedelta(minutes=1)

    all_stops: list[tuple[int, int]] = [
        (ruta_id, stop_id)
        for ruta_id, stop_ids in stops_by_route.items()
        for stop_id in stop_ids
    ]

    records: list[tuple] = []
    for _ in range(2000):
        ruta_id, stop_id = random.choice(all_stops)

        # ── Scheduled time: random point in past 30 days ──────
        days_ago   = random.randint(0, 29)
        hour       = random.randint(5, 22)
        minute     = random.choice([0, 15, 30, 45])
        programada = now - timedelta(
            days=days_ago, hours=(23 - hour), minutes=(59 - minute)
        )

        # ── Realistic delay distribution ──────────────────────
        rand = random.random()
        if rand < 0.65:
            delay_min = random.uniform(-1, 3)
        elif rand < 0.90:
            delay_min = random.uniform(3.01, 10)
        else:
            delay_min = random.uniform(10.01, 35)

        real_arribo = programada + timedelta(minutes=delay_min)

        # ── Trigger 1 guard: real_arribo must be in the past ──
        # Clamp to 1 minute before now; this also satisfies the
        # "not more than 24 h in future" constraint with margin.
        if real_arribo > arribo_ceiling:
            real_arribo = arribo_ceiling

        # ── real_salida: a few minutes after arribo, also past ─
        real_salida = real_arribo + timedelta(minutes=random.randint(1, 4))
        if real_salida > arribo_ceiling:
            real_salida = arribo_ceiling

        # ── Trigger 2 guard: aforo <= capacidad_maxima ────────
        # Use the stop's actual capacity recorded at insert time.
        cap   = stop_capacity.get(stop_id, 500)
        # Generate aforo in [10, 90 % of capacity] to leave headroom.
        aforo = random.randint(10, max(10, int(cap * 0.90)))

        records.append((
            stop_id, ruta_id,
            programada, real_arribo, real_salida,
            aforo,
        ))

    psycopg2.extras.execute_batch(
        cursor,
        "INSERT INTO registros_arribo "
        "    (id_parada, id_ruta, fecha_hora_programada, "
        "     fecha_hora_real_arribo, fecha_hora_real_salida, aforo) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        records,
    )
    log.info("Inserted %d arrival records.", len(records))


def insert_incidents(
    cursor,
    route_ids:      list[int],
    stops_by_route: dict[int, list[int]],
) -> None:
    """Generate 100 incident records with varied severity and type."""
    tipos = [
        "Falla mecánica", "Desvío de ruta", "Accidente vial",
        "Saturación de aforo", "Interrupción por manifestación",
        "Falla eléctrica", "Incidente de seguridad", "Obras en vía",
        "Clima adverso", "Retraso operativo",
    ]
    severidades = ["baja", "media", "alta", "critica"]
    pesos       = [0.40, 0.35, 0.18, 0.07]

    records: list[tuple] = []
    now = datetime.now(tz=timezone.utc)

    for _ in range(100):
        ruta_id   = random.choice(route_ids)
        stop_ids  = stops_by_route[ruta_id]
        id_parada = random.choice(stop_ids) if random.random() > 0.2 else None
        tipo      = random.choice(tipos)
        sev       = random.choices(severidades, weights=pesos, k=1)[0]
        created   = now - timedelta(
            days=random.randint(0, 60), hours=random.randint(0, 23)
        )
        activa = random.random() > 0.3

        records.append((
            ruta_id, id_parada, tipo,
            f"{tipo} en {'parada' if id_parada else 'la ruta'}.",
            sev, activa, created, created,
        ))

    psycopg2.extras.execute_batch(
        cursor,
        "INSERT INTO incidencias "
        "    (id_ruta, id_parada, tipo, descripcion, "
        "     severidad, activa, created_at, updated_at) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        records,
    )
    log.info("Inserted %d incident records.", len(records))


# ── NoSQL upsert ──────────────────────────────────────────────────────────────

def upsert_mongo_routes(
    mongo_db,
    routes_data:    list[dict],
    route_ids:      list[int],
    stops_by_route: dict[int, list[int]],
) -> None:
    """Upsert one `rutas_detalle` document per route into MongoDB."""
    collection = mongo_db["rutas_detalle"]
    operations: list[UpdateOne] = []

    for ruta_id, r in zip(route_ids, routes_data):
        stop_ids     = stops_by_route[ruta_id]
        paradas_docs = [
            {
                "id":     stop_id,
                "nombre": nombre,
                "orden":  order,
                "lat":    lat,
                "lon":    lon,
                "puntualidad_pct":      None,
                "retraso_promedio_min": None,
            }
            for order, (stop_id, (nombre, lat, lon))
            in enumerate(zip(stop_ids, r["paradas"]), start=1)
        ]
        doc = {
            "_id":      ruta_id,
            "nombre":   r["nombre"],
            "tipo":     r["tipo"],
            "color_hex": r["color_hex"],
            "paradas":  paradas_docs,
            "kpis": {
                "puntualidad_pct":      None,
                "retraso_promedio_min": None,
                "demanda_total_hoy":    0,
            },
            "etl_meta": {"last_run": None, "records_processed": 0},
        }
        operations.append(
            UpdateOne({"_id": ruta_id}, {"$set": doc}, upsert=True)
        )

    if operations:
        result = collection.bulk_write(operations)
        log.info(
            "MongoDB rutas_detalle: upserted=%d matched=%d",
            result.upserted_count, result.matched_count,
        )


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    log.info("=== BDM-1301 Seed Script started ===")

    if SEED_SOURCE_FILE and Path(SEED_SOURCE_FILE).exists():
        log.info("Loading route data from CSV: %s", SEED_SOURCE_FILE)
        routes_data = load_routes_from_csv(SEED_SOURCE_FILE)
    else:
        if SEED_SOURCE_FILE:
            log.warning(
                "SEED_SOURCE_FILE=%s not found — using built-in CDMX data.",
                SEED_SOURCE_FILE,
            )
        routes_data = ROUTES_BUILTIN

    # ── PostgreSQL ────────────────────────────────────────────────────────────
    try:
        pg_conn = get_pg_conn()
    except Exception as exc:
        log.error("Cannot connect to PostgreSQL: %s", exc)
        sys.exit(1)

    try:
        with pg_conn:                           # auto-rollback on exception
            with pg_conn.cursor() as cur:
                if already_seeded(cur):
                    log.info("Seed skipped (SQL already has data).")
                    return

                route_ids, stops_by_route, stop_capacity = insert_routes_and_stops(
                    cur, routes_data
                )
                insert_schedules(cur, stops_by_route)
                insert_arrivals(cur, stops_by_route, stop_capacity)
                insert_incidents(cur, route_ids, stops_by_route)

        log.info("PostgreSQL seed committed successfully.")
    except Exception as exc:
        log.exception("PostgreSQL seed failed: %s", exc)
        sys.exit(1)
    finally:
        pg_conn.close()

    # ── MongoDB ───────────────────────────────────────────────────────────────
    try:
        mongo_db = get_mongo_db()
        upsert_mongo_routes(mongo_db, routes_data, route_ids, stops_by_route)
        log.info("MongoDB seed completed successfully.")
    except Exception as exc:
        log.error("MongoDB upsert failed (SQL data is intact): %s", exc)

    log.info("=== Seed Script finished ===")


if __name__ == "__main__":
    main()