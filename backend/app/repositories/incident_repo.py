"""Incident repository — parameterised queries, no ORM."""
from __future__ import annotations
from typing import Optional
from app.models.incident import IncidentCreate, IncidentUpdate


def list_incidents(
    conn,
    id_ruta: Optional[int],
    tipo: Optional[str],
    page: int,
    page_size: int,
) -> tuple[list[dict], int]:
    offset = (page - 1) * page_size
    filters = ["activa = TRUE"]
    params: list = []

    if id_ruta is not None:
        filters.append("id_ruta = %s")
        params.append(id_ruta)
    if tipo is not None:
        filters.append("tipo ILIKE %s")
        params.append(f"%{tipo}%")

    where = "WHERE " + " AND ".join(filters)

    with conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) FROM incidencias {where}", params)
        total = cur.fetchone()["count"]

        cur.execute(
            f"""
            SELECT id, id_ruta, id_parada, tipo, descripcion,
                   severidad, activa, created_at, updated_at
            FROM incidencias {where}
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
            """,
            params + [page_size, offset],
        )
        rows = [dict(r) for r in cur.fetchall()]

    return rows, total


def get_incident_by_id(conn, incident_id: int) -> Optional[dict]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, id_ruta, id_parada, tipo, descripcion,
                   severidad, activa, created_at, updated_at
            FROM incidencias WHERE id = %s
            """,
            (incident_id,),
        )
        row = cur.fetchone()
        return dict(row) if row else None


def create_incident(conn, payload: IncidentCreate) -> dict:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO incidencias (id_ruta, id_parada, tipo, descripcion, severidad)
            VALUES (%s, %s, %s, %s, %s)
            RETURNING id
            """,
            (
                payload.id_ruta,
                payload.id_parada,
                payload.tipo,
                payload.descripcion,
                payload.severidad,
            ),
        )
        new_id = cur.fetchone()["id"]
        conn.commit()
    return get_incident_by_id(conn, new_id)


def update_incident(
    conn, incident_id: int, payload: IncidentUpdate
) -> Optional[dict]:
    # Build a dynamic SET clause from non-None fields
    updates = payload.model_dump(exclude_none=True)
    if not updates:
        return get_incident_by_id(conn, incident_id)

    set_clause = ", ".join(f"{k} = %s" for k in updates)
    values = list(updates.values()) + [incident_id]

    with conn.cursor() as cur:
        cur.execute(
            f"""
            UPDATE incidencias SET {set_clause}
            WHERE id = %s AND activa = TRUE
            RETURNING id
            """,
            values,
        )
        row = cur.fetchone()
        conn.commit()
        if row is None:
            return None
    return get_incident_by_id(conn, incident_id)


def soft_delete_incident(conn, incident_id: int) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE incidencias SET activa = FALSE
            WHERE id = %s AND activa = TRUE
            RETURNING id
            """,
            (incident_id,),
        )
        deleted = cur.fetchone() is not None
        conn.commit()
    return deleted