from __future__ import annotations
from typing import Optional
from pydantic import BaseModel


class StopOut(BaseModel):
    id: int
    id_ruta: int
    nombre: str
    orden_en_ruta: int
    latitud: float
    longitud: float
    capacidad_maxima: int
    activa: bool
    puntualidad_pct: Optional[float] = None
    retraso_promedio_min: Optional[float] = None