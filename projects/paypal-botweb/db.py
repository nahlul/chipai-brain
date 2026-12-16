"""SQLite untuk job, event, dan API key — dipakai bersama oleh bot dan web."""

from __future__ import annotations

import json
import os
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = Path(os.getenv("APP_DB", DATA_DIR / "app.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id        TEXT PRIMARY KEY,
    source    TEXT NOT NULL,
    owner     TEXT NOT NULL DEFAULT '',
    email     TEXT NOT NULL,
    password  TEXT NOT NULL DEFAULT '',
    cc        TEXT NOT NULL DEFAULT '',
    exp       TEXT NOT NULL DEFAULT '',
    cvv       TEXT NOT NULL DEFAULT '',
    holder    TEXT NOT NULL DEFAULT '',
    card_last4 TEXT NOT NULL DEFAULT '',
    status    TEXT NOT NULL DEFAULT 'QUEUED',
    step      TEXT NOT NULL DEFAULT 'queued',
    reason    TEXT NOT NULL DEFAULT '',
    screenshot TEXT NOT NULL DEFAULT '',
    created   REAL NOT NULL,
    updated   REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id     INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT NOT NULL,
    ts     REAL NOT NULL,
    step   TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'info',
    detail TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_events_job ON events(job_id, id);
CREATE TABLE IF NOT EXISTS keys (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name      TEXT NOT NULL UNIQUE,
    key       TEXT NOT NULL UNIQUE,
    role      TEXT NOT NULL DEFAULT 'user',
    active    INTEGER NOT NULL DEFAULT 1,
    created   REAL NOT NULL,
    last_used REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init() -> None:
    with connect() as conn:
        conn.executescript(SCHEMA)


# ------------------------------------------------------------------ jobs


def new_id() -> str:
    return time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3)


def create_job(source: str, owner: str, email: str, password: str, cc: str,
               exp: str, cvv: str, holder: str = "") -> str:
    job_id = new_id()
    now = time.time()
    with connect() as conn:
        conn.execute(
            "INSERT INTO jobs (id, source, owner, email, password, cc, exp, cvv, holder,"
            " card_last4, status, step, created, updated)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (job_id, source, owner, email, password, cc, exp, cvv, holder,
             cc[-4:] if cc else "", "QUEUED", "queued", now, now),
        )
    return job_id


def update_job(job_id: str, **fields: Any) -> None:
    if not fields:
        return
    fields["updated"] = time.time()
    cols = ", ".join(f"{k} = ?" for k in fields)
    with connect() as conn:
        conn.execute(f"UPDATE jobs SET {cols} WHERE id = ?", (*fields.values(), job_id))


def clear_secrets(job_id: str) -> None:
    with connect() as conn:
        conn.execute(
            "UPDATE jobs SET password = '', cc = '', cvv = '' WHERE id = ?", (job_id,)
        )


def get_job(job_id: str) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    return dict(row) if row else None


def list_jobs(owner: str | None = None, limit: int = 50) -> list[dict]:
    sql = "SELECT * FROM jobs"
    args: list[Any] = []
    if owner:
        sql += " WHERE owner = ?"
        args.append(owner)
    sql += " ORDER BY created DESC LIMIT ?"
    args.append(limit)
    with connect() as conn:
        return [dict(r) for r in conn.execute(sql, args)]


def add_event(job_id: str, step: str, status: str, detail: str) -> None:
    with connect() as conn:
        conn.execute(
            "INSERT INTO events (job_id, ts, step, status, detail) VALUES (?,?,?,?,?)",
            (job_id, time.time(), step, status, detail[:1000]),
        )


def job_events(job_id: str, limit: int = 200) -> list[dict]:
    with connect() as conn:
        rows = conn.execute(
            "SELECT ts, step, status, detail FROM events WHERE job_id = ?"
            " ORDER BY id DESC LIMIT ?",
            (job_id, limit),
        )
        return [dict(r) for r in reversed(list(rows))]


# ------------------------------------------------------------------ keys


def create_key(name: str, role: str = "user") -> dict:
    key = "pk_" + secrets.token_urlsafe(32)
    with connect() as conn:
        conn.execute(
            "INSERT INTO keys (name, key, role, active, created) VALUES (?,?,?,1,?)",
            (name, key, role, time.time()),
        )
        row = conn.execute("SELECT * FROM keys WHERE key = ?", (key,)).fetchone()
    return dict(row)


def list_keys() -> list[dict]:
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM keys ORDER BY id")]


def get_key(key: str) -> dict | None:
    with connect() as conn:
        row = conn.execute("SELECT * FROM keys WHERE key = ?", (key,)).fetchone()
    return dict(row) if row else None


def touch_key(key: str) -> None:
    with connect() as conn:
        conn.execute("UPDATE keys SET last_used = ? WHERE key = ?", (time.time(), key))


def set_key_active(name: str, active: bool) -> bool:
    with connect() as conn:
        cur = conn.execute("UPDATE keys SET active = ? WHERE name = ?", (1 if active else 0, name))
        return cur.rowcount > 0


def delete_key(name: str) -> bool:
    with connect() as conn:
        cur = conn.execute("DELETE FROM keys WHERE name = ?", (name,))
        return cur.rowcount > 0


# ------------------------------------------------------------------ settings


def set_setting(key: str, value: Any) -> None:
    payload = value if isinstance(value, str) else json.dumps(value)
    with connect() as conn:
        conn.execute(
            "INSERT INTO settings (key, value) VALUES (?,?)"
            " ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, payload),
        )


def get_setting(key: str, default: Any = None) -> Any:
    with connect() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    if not row:
        return default
    raw = row["value"]
    try:
        return json.loads(raw)
    except Exception:  # noqa: BLE001
        return raw


init()
