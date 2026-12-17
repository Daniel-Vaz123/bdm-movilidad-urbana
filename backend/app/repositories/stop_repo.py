"""Stop repository."""
from __future__ import annotations
from typing import Optional


def list_stops(conn, id_ruta: Optional[int] = None) -> list[dict]:
    with conn.cursor() as cur:
        if id_ruta is not None:
            cur.execute(
                """
                SELECT id, id_ruta, nombre, orden_en_ruta,
                       latitud, longitud, capacidad_maxima, activa
                FROM paradas
                WHERE id_ruta = %s AND activa = TRUE
                ORDER BY orden_en_ruta
                """,
                (id_ruta,),
            )
        else:
            cur.execute(
                """
                SELECT id, id_ruta, nombre, orden_en_ruta,
                       latitud, longitud, capacidad_maxima, activa
                FROM paradas
                WHERE activa = TRUE
                ORDER BY id_ruta, orden_en_ruta
                """
            )
        return [dict(row) for row in cur.fetchall()]