from __future__ import annotations
from typing import Optional
from fastapi import HTTPException
from app.models.incident import IncidentCreate, IncidentUpdate
from app.repositories import incident_repo


def list_incidents(conn, id_ruta, tipo, page, page_size):
    return incident_repo.list_incidents(conn, id_ruta, tipo, page, page_size)


def create_incident(conn, payload: IncidentCreate) -> dict:
    try:
        return incident_repo.create_incident(conn, payload)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


def update_incident(conn, incident_id: int, payload: IncidentUpdate) -> dict:
    result = incident_repo.update_incident(conn, incident_id, payload)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Incidencia {incident_id} no encontrada.")
    return result


def delete_incident(conn, incident_id: int) -> None:
    deleted = incident_repo.soft_delete_incident(conn, incident_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Incidencia {incident_id} no encontrada.")