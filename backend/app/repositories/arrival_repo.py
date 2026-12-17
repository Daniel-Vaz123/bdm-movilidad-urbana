"""Arrival repository — calls sp_registrar_arribo for inserts."""
from __future__ import annotations
from datetime import date
from typing import Optional
from app.models.arrival import ArrivalCreate


def create_arrival(conn, payload: ArrivalCreate) -> dict:
    """
    Calls sp_registrar_arribo(OUT p_new_id, IN ...).
    The OUT parameter is first in the signature (PostgreSQL 16 fix).
    psycopg2 CALL syntax: CALL proc(out_var, in1, in2, ...)
    We use a wrapper SELECT to retrieve the OUT value.
    """
    with conn.cursor() as cur:
        cur.execute(
            """
            CALL sp_registrar_arribo(
                NULL,   -- OUT p_new_id
                %s,     -- p_id_parada
                %s,     -- p_id_ruta
                %s,     -- p_fecha_hora_programada
                %s,     -- p_fecha_hora_real
                %s,     -- p_fecha_hora_salida
                %s      -- p_aforo
            )
            """,
            (
                payload.id_parada,
                payload.id_ruta,
                payload.fecha_hora_programada,
                payload.fecha_hora_real_arribo,
                payload.fecha_hora_real_salida,
                payload.aforo,
            ),
        )
        # psycopg2 returns the OUT value in the result set for CALL
        row = cur.fetchone()
        new_id = row[0] if row else None
        conn.commit()
        if new_id is None:
            raise RuntimeError("sp_registrar_arribo returned no ID.")
        return get_arrival_by_id(conn, new_id)


def get_arrival_by_id(conn, arrival_id: int) -> Optional[dict]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, id_parada, id_ruta, fecha_hora_programada,
                   fecha_hora_real_arribo, fecha_hora_real_salida,
                   aforo, retraso_min
            FROM registros_arribo WHERE id = %s
            """,
            (arrival_id,),
        )
        row = cur.fetchone()
        return dict(row) if row else None


def list_arrivals(
    conn,
    id_ruta: Optional[int],
    fecha: Optional[date],
    page: int,
    page_size: int,
) -> tuple[list[dict], int]:
    offset = (page - 1) * page_size
    filters = []
    params: list = []

    if id_ruta is not None:
        filters.append("id_ruta = %s")
        params.append(id_ruta)
    if fecha is not None:
        filters.append("fecha_hora_real_arribo::date = %s")
        params.append(fecha)

    where = ("WHERE " + " AND ".join(filters)) if filters else ""

    with conn.cursor() as cur:
        cur.execute(
            f"SELECT COUNT(*) FROM registros_arribo {where}", params
        )
        total = cur.fetchone()["count"]

        cur.execute(
            f"""
            SELECT id, id_parada, id_ruta, fecha_hora_programada,
                   fecha_hora_real_arribo, fecha_hora_real_salida,
                   aforo, retraso_min
            FROM registros_arribo {where}
            ORDER BY fecha_hora_real_arribo DESC NULLS LAST
            LIMIT %s OFFSET %s
            """,
            params + [page_size, offset],
        )
        rows = [dict(r) for r in cur.fetchall()]

    return rows, total