from __future__ import annotations
from fastapi import APIRouter, Depends
from app.db.sql_client import get_sql_conn
from app.services import route_service
from app.models.common import Envelope
from app.models.route import RouteOut

router = APIRouter(prefix="/routes", tags=["routes"])


@router.get("", response_model=Envelope[RouteOut])
def list_routes(conn=Depends(get_sql_conn)):
    data = route_service.list_routes(conn)
    return Envelope(data=data, total=len(data), page=1, page_size=len(data))


@router.get("/{route_id}", response_model=RouteOut)
def get_route(route_id: int, conn=Depends(get_sql_conn)):
    return route_service.get_route(conn, route_id)