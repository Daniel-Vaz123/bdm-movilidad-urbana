from __future__ import annotations
from typing import Optional
from app.repositories import report_repo


def get_master_detail(conn, id_ruta: Optional[int] = None) -> list[dict]:
    return report_repo.get_master_detail(conn, id_ruta)