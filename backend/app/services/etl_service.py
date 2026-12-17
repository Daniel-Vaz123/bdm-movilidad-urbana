"""
ETL service — triggers the pipeline as a background subprocess
and manages run-metadata via the NoSQL repository.
"""
from __future__ import annotations
import asyncio
import sys
from pathlib import Path
from typing import Optional
from pymongo.database import Database
from app.repositories import etl_repo


def get_etl_status(db: Database) -> Optional[dict]:
    return etl_repo.get_latest_run(db)


async def trigger_etl_run(db: Database) -> dict:
    """
    Launch etl_movilidad.py as a subprocess so it runs independently
    of the request lifecycle.  Returns the new run-metadata document.
    """
    etl_script = Path("/app/etl/etl_movilidad.py")
    if not etl_script.exists():
        return {"estado": "error", "detail": f"ETL script not found at {etl_script}"}

    proc = await asyncio.create_subprocess_exec(
        sys.executable, str(etl_script),
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    # Fire-and-forget; return immediately so the request does not hang
    asyncio.ensure_future(_wait_and_log(proc))
    return {"estado": "iniciado", "pid": proc.pid}


async def _wait_and_log(proc) -> None:
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        import logging
        logging.getLogger("etl_service").error(
            "ETL subprocess failed (rc=%d): %s", proc.returncode,
            stderr.decode(errors="replace")
        )