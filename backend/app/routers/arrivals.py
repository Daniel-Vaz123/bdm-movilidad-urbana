from __future__ import annotations
from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.db.sql_client import get_sql_conn
from app.services import arrival_service
from app.models.common import Envelope
from app.models.arrival import ArrivalCreate, ArrivalOut

router = APIRouter(prefix="/arrivals", tags=["arrivals"])


@router.get("", response_model=Envelope[ArrivalOut])
def list_arrivals(
    id_ruta: Optional[int] = Query(None),
    fecha: Optional[date] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    conn=Depends(get_sql_conn),
):
    rows, total = arrival_service.list_arrivals(conn, id_ruta, fecha, page, page_size)
    return Envelope(data=rows, total=total, page=page, page_size=page_size)


@router.post("", response_model=ArrivalOut, status_code=201)
def create_arrival(payload: ArrivalCreate, conn=Depends(get_sql_conn)):
    return arrival_service.create_arrival(conn, payload)