from __future__ import annotations
from fastapi import HTTPException
from app.repositories import route_repo


def list_routes(conn) -> list[dict]:
    return route_repo.list_routes(conn)


def get_route(conn, route_id: int) -> dict:
    route = route_repo.get_route_by_id(conn, route_id)
    if route is None:
        raise HTTPException(status_code=404, detail=f"Ruta {route_id} no encontrada.")
    return route