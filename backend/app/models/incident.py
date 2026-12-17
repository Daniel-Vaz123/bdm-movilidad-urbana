from __future__ import annotations
from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel


Severidad = Literal["baja", "media", "alta", "critica"]


class IncidentCreate(BaseModel):
    id_ruta: int
    id_parada: Optional[int] = None
    tipo: str
    descripcion: Optional[str] = None
    severidad: Severidad


class IncidentUpdate(BaseModel):
    id_parada: Optional[int] = None
    tipo: Optional[str] = None
    descripcion: Optional[str] = None
    severidad: Optional[Severidad] = None
    activa: Optional[bool] = None


class IncidentOut(BaseModel):
    id: int
    id_ruta: int
    id_parada: Optional[int] = None
    tipo: str
    descripcion: Optional[str] = None
    severidad: str
    activa: bool
    created_at: datetime
    updated_at: datetime