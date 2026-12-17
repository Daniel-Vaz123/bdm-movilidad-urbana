"""Route repository — queries vw_puntualidad_ruta and rutas table."""
from __future__ import annotations
from typing import Optional


def list_routes(conn) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                r.id, r.nombre, r.tipo, r.color_hex, r.activa, r.created_at,
                COALESCE(v.total_arribos, 0)      AS total_arribos,
                COALESCE(v.arribos_a_tiempo, 0)   AS arribos_a_tiempo,
                v.puntualidad_pct,
                v.retraso_promedio_min
            FROM rutas r
            LEFT JOIN vw_puntualidad_ruta v ON v.id_ruta = r.id
            WHERE r.activa = TRUE
            ORDER BY r.id
            """
        )
        return [dict(row) for row in cur.fetchall()]


def get_route_by_id(conn, route_id: int) -> Optional[dict]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                r.id, r.nombre, r.tipo, r.color_hex, r.activa, r.created_at,
                COALESCE(v.total_arribos, 0)      AS total_arribos,
                COALESCE(v.arribos_a_tiempo, 0)   AS arribos_a_tiempo,
                v.puntualidad_pct,
                v.retraso_promedio_min
            FROM rutas r
            LEFT JOIN vw_puntualidad_ruta v ON v.id_ruta = r.id
            WHERE r.id = %s
            """,
            (route_id,),
        )
        row = cur.fetchone()
        return dict(row) if row else None