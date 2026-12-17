"""Report repository — calls sp_consultar_reporte_maestro_detalle."""
from __future__ import annotations
from typing import Optional


def get_master_detail(conn, id_ruta: Optional[int] = None) -> list[dict]:
    with conn.cursor() as cur:
        cur.execute(
            "SELECT * FROM sp_consultar_reporte_maestro_detalle(%s)",
            (id_ruta,),
        )
        return [dict(r) for r in cur.fetchall()]