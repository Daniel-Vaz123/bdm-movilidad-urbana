"""
backend/app/db/nosql_client.py
-------------------------------
Provides a pymongo Database handle as a FastAPI dependency.
A single MongoClient is reused across requests (pymongo is thread-safe).
"""
from __future__ import annotations

from functools import lru_cache
from typing import Generator

from pymongo import MongoClient
from pymongo.database import Database

from app.core.config import get_settings


@lru_cache(maxsize=1)
def _get_mongo_client() -> MongoClient:
    s = get_settings()
    return MongoClient(
        s.effective_mongo_uri,
        serverSelectionTimeoutMS=5_000,
        connectTimeoutMS=5_000,
    )


def get_nosql_db() -> Generator:
    """
    FastAPI dependency.  Yields the pymongo Database object.
    The MongoClient is shared (cached); no per-request teardown needed.

    Usage:
        @router.get("/")
        def endpoint(db = Depends(get_nosql_db)):
            ...
    """
    client = _get_mongo_client()
    db_name = get_settings().mongo_db_name
    yield client[db_name]


def probe_nosql() -> str:
    """
    Health-check helper.  Returns "connected" or an error message.
    Does NOT raise so the /health endpoint always responds.
    """
    try:
        client = _get_mongo_client()
        client.admin.command("ping")
        return "connected"
    except Exception as exc:
        return f"error: {exc}"