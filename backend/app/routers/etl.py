from __future__ import annotations
from fastapi import APIRouter, Depends
from app.db.nosql_client import get_nosql_db
from app.services import etl_service

router = APIRouter(prefix="/etl", tags=["etl"])


@router.get("/status")
def etl_status(db=Depends(get_nosql_db)):
    result = etl_service.get_etl_status(db)
    if result is None:
        return {"estado": "sin_ejecuciones", "detalle": "El ETL no se ha ejecutado aún."}
    return result


@router.post("/run", status_code=202)
async def run_etl(db=Depends(get_nosql_db)):
    return await etl_service.trigger_etl_run(db)