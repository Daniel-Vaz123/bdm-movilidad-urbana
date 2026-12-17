from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.db.sql_client import get_sql_conn
from app.services.route_service import get_route   # validates route exists
from app.repositories import stop_repo
from app.models.common import Envelope
from app.models.stop import StopOut

router = APIRouter(prefix="/stops", tags=["stops"])


@router.get("", response_model=Envelope[StopOut])
def list_stops(
    id_ruta: Optional[int] = Query(None),
    conn=Depends(get_sql_conn),
):
    data = stop_repo.list_stops(conn, id_ruta)
    return Envelope(data=data, total=len(data), page=1, page_size=len(data))