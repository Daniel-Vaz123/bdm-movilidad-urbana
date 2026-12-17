from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.db.sql_client import get_sql_conn
from app.services import incident_service
from app.models.common import Envelope
from app.models.incident import IncidentCreate, IncidentUpdate, IncidentOut

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=Envelope[IncidentOut])
def list_incidents(
    id_ruta: Optional[int] = Query(None),
    tipo: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    conn=Depends(get_sql_conn),
):
    rows, total = incident_service.list_incidents(conn, id_ruta, tipo, page, page_size)
    return Envelope(data=rows, total=total, page=page, page_size=page_size)


@router.post("", response_model=IncidentOut, status_code=201)
def create_incident(payload: IncidentCreate, conn=Depends(get_sql_conn)):
    return incident_service.create_incident(conn, payload)


@router.put("/{incident_id}", response_model=IncidentOut)
def update_incident(
    incident_id: int,
    payload: IncidentUpdate,
    conn=Depends(get_sql_conn),
):
    return incident_service.update_incident(conn, incident_id, payload)


@router.delete("/{incident_id}", status_code=204)
def delete_incident(incident_id: int, conn=Depends(get_sql_conn)):
    incident_service.delete_incident(conn, incident_id)