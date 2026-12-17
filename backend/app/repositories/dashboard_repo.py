"""Dashboard repository — reads SQL views for KPI and demand data."""
from __future__ import annotations
from typing import Optional


def get_kpis(conn) -> dict:
    with conn.cursor() as cur:
        # Global puntualidad from the view
        cur.execute(
            """
            SELECT
                ROUND(AVG(puntualidad_pct), 2)   AS puntualidad_global,
                SUM(total_arribos)               AS total_arribos
            FROM vw_puntualidad_ruta
            """
        )
        agg = dict(cur.fetchone())

        # Active routes
        cur.execute("SELECT COUNT(*) FROM rutas WHERE activa = TRUE")
        agg["rutas_activas"] = cur.fetchone()["count"]

        # Open incidents
        cur.execute(
            "SELECT COUNT(*) FROM incidencias WHERE activa = TRUE"
        )
        agg["incidencias_abiertas"] = cur.fetchone()["count"]

        # Total passengers today
        cur.execute(
            """
            SELECT COALESCE(SUM(aforo), 0) AS pasajeros_hoy
            FROM registros_arribo
            WHERE fecha_hora_real_arribo::date = CURRENT_DATE
            """
        )
        agg["pasajeros_hoy"] = cur.fetchone()["pasajeros_hoy"]

    return agg


def get_demand(conn, id_ruta: Optional[int] = None) -> list[dict]:
    with conn.cursor() as cur:
        if id_ruta is not None:
            cur.execute(
                """
                SELECT id_ruta, nombre_ruta, franja_horaria,
                       demanda_total, num_servicios
                FROM vw_demanda_horaria
                WHERE id_ruta = %s
                ORDER BY id_ruta,
                    CASE franja_horaria
                        WHEN 'Madrugada'      THEN 1
                        WHEN 'Valle Temprano' THEN 2
                        WHEN 'Pico AM'        THEN 3
                        WHEN 'Intermedia'     THEN 4
                        WHEN 'Pico PM'        THEN 5
                        ELSE 6 END
                """,
                (id_ruta,),
            )
        else:
            cur.execute(
                """
                SELECT id_ruta, nombre_ruta, franja_horaria,
                       demanda_total, num_servicios
                FROM vw_demanda_horaria
                ORDER BY id_ruta,
                    CASE franja_horaria
                        WHEN 'Madrugada'      THEN 1
                        WHEN 'Valle Temprano' THEN 2
                        WHEN 'Pico AM'        THEN 3
                        WHEN 'Intermedia'     THEN 4
                        WHEN 'Pico PM'        THEN 5
                        ELSE 6 END
                """
            )
        return [dict(r) for r in cur.fetchall()]