from __future__ import annotations
from datetime import date
from typing import Optional
from fastapi import HTTPException
from app.models.arrival import ArrivalCreate
from app.repositories import arrival_repo


def create_arrival(conn, payload: ArrivalCreate) -> dict:
    try:
        return arrival_repo.create_arrival(conn, payload)
    except Exception as exc:
        msg = str(exc)
        if "capacidad" in msg.lower() or "aforo" in msg.lower():
            raise HTTPException(status_code=400, detail=msg)
        if "futuro" in msg.lower():
            raise HTTPException(status_code=400, detail=msg)
        raise HTTPException(status_code=500, detail=f"Error al registrar arribo: {msg}")


def list_arrivals(
    conn,
    id_ruta: Optional[int],
    fecha: Optional[date],
    page: int,
    page_size: int,
) -> tuple[list[dict], int]:
    return arrival_repo.list_arrivals(conn, id_ruta, fecha, page, page_size)