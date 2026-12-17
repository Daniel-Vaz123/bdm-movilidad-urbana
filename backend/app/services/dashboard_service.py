from __future__ import annotations
from typing import Optional
from app.repositories import dashboard_repo


def get_kpis(conn) -> dict:
    return dashboard_repo.get_kpis(conn)


def get_demand(conn, id_ruta: Optional[int] = None) -> list[dict]:
    return dashboard_repo.get_demand(conn, id_ruta)