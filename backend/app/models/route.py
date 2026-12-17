from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class RouteOut(BaseModel):
    id: int
    nombre: str
    tipo: str
    color_hex: str
    activa: bool
    total_arribos: Optional[int] = 0
    arribos_a_tiempo: Optional[int] = 0
    puntualidad_pct: Optional[float] = None
    retraso_promedio_min: Optional[float] = None
    created_at: Optional[datetime] = None