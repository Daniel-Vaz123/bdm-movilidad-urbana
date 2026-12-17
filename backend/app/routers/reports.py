from __future__ import annotations
from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.db.sql_client import get_sql_conn
from app.services import report_service

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/master-detail")
def master_detail(
    id_ruta: Optional[int] = Query(None),
    conn=Depends(get_sql_conn),
):
    return report_service.get_master_detail(conn, id_ruta)