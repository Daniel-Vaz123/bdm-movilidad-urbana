"""
backend/app/db/sql_client.py
----------------------------
Provides a psycopg2 (PostgreSQL) or pyodbc (SQL Server) connection
as a FastAPI dependency.  The connection is opened per-request and
closed in the finally block so the pool is never exhausted.
"""
from __future__ import annotations

from typing import Generator

import psycopg2
import psycopg2.extras
import psycopg2.extensions

from app.core.config import get_settings


def _make_pg_conn() -> psycopg2.extensions.connection:
    s = get_settings()
    return psycopg2.connect(
        host=s.POSTGRES_HOST,
        port=s.POSTGRES_PORT,
        dbname=s.POSTGRES_DB,
        user=s.POSTGRES_USER,
        password=s.POSTGRES_PASSWORD,
        # Return dicts from cursor.fetchone() / fetchall()
        cursor_factory=psycopg2.extras.RealDictCursor,
        connect_timeout=10,
    )


def _make_sqlserver_conn():
    """Return a pyodbc connection for SQL Server / Azure SQL."""
    import pyodbc  # deferred import — only installed path matters
    s = get_settings()
    if not s.SQLSERVER_CONN_STR:
        raise RuntimeError(
            "DB_ENGINE=sqlserver but SQLSERVER_CONN_STR is empty."
        )
    return pyodbc.connect(s.SQLSERVER_CONN_STR, timeout=10)


def get_sql_conn() -> Generator:
    """
    FastAPI dependency.  Yields an open DB connection and closes it
    after the request completes (success or error).

    Usage:
        @router.get("/")
        def endpoint(conn = Depends(get_sql_conn)):
            ...
    """
    s = get_settings()
    conn = (
        _make_pg_conn()
        if s.DB_ENGINE == "postgresql"
        else _make_sqlserver_conn()
    )
    try:
        yield conn
    finally:
        conn.close()


def probe_sql() -> str:
    """
    Health-check helper.  Returns "connected" or an error message.
    Does NOT raise so the /health endpoint always responds.
    """
    try:
        conn = (
            _make_pg_conn()
            if get_settings().DB_ENGINE == "postgresql"
            else _make_sqlserver_conn()
        )
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
        conn.close()
        return "connected"
    except Exception as exc:
        return f"error: {exc}"