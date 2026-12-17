"""ETL repository — reads/writes the etl_runs and agregados_etl NoSQL collections."""
from __future__ import annotations
from typing import Optional
from datetime import datetime, timezone
from pymongo.database import Database
from pymongo import DESCENDING


def get_latest_run(db: Database) -> Optional[dict]:
    doc = db["etl_runs"].find_one(
        {}, sort=[("inicio", DESCENDING)]
    )
    if doc:
        doc["_id"] = str(doc["_id"])
    return doc


def upsert_run_metadata(db: Database, metadata: dict) -> None:
    db["etl_runs"].insert_one(metadata)


# ── Report master-detail lives in the SQL repo ────────────────