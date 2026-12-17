from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.db.sql_client import get_sql_conn
from app.services import dashboard_service

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/kpis")
def get_kpis(conn=Depends(get_sql_conn)):
    return dashboard_service.get_kpis(conn)


@router.get("/demand")
def get_demand(
    id_ruta: Optional[int] = Query(None),
    conn=Depends(get_sql_conn),
):
    return dashboard_service.get_demand(conn, id_ruta)