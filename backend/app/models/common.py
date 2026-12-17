"""Shared response types used across all routers."""
from __future__ import annotations
from typing import Generic, TypeVar, List, Optional, Any
from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class Envelope(BaseModel, Generic[T]):
    """Standard list-response wrapper."""
    model_config = ConfigDict(arbitrary_types_allowed=True)
    data: List[T]
    total: int
    page: int
    page_size: int


class ErrorDetail(BaseModel):
    detail: str
    field_errors: Optional[List[Any]] = None