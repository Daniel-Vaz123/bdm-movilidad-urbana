from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ArrivalCreate(BaseModel):
    id_parada: int
    id_ruta: int
    fecha_hora_programada: datetime
    fecha_hora_real_arribo: datetime
    fecha_hora_real_salida: Optional[datetime] = None
    aforo: int = Field(default=0, ge=0)


class ArrivalOut(BaseModel):
    id: int
    id_parada: int
    id_ruta: int
    fecha_hora_programada: datetime
    fecha_hora_real_arribo: Optional[datetime] = None
    fecha_hora_real_salida: Optional[datetime] = None
    aforo: int
    retraso_min: Optional[float] = None