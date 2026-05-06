"""
db/database.py
--------------
SQLite schema & connection for MABA run/agent-output history.

Tables
------
runs
    run_id          TEXT  PRIMARY KEY
    project_name    TEXT
    project_type    TEXT
    priority        TEXT
    client_name     TEXT
    deadline        TEXT
    status          TEXT   (queued | running | completed | failed)
    created_at      TEXT   ISO-8601
    updated_at      TEXT   ISO-8601

agent_outputs
    id              INTEGER PRIMARY KEY AUTOINCREMENT
    run_id          TEXT    REFERENCES runs(run_id)
    agent_name      TEXT
    status          TEXT    (pending | running | completed | failed)
    output          TEXT    (Markdown content produced by the agent)
    tokens_in       INTEGER
    tokens_out      INTEGER
    tokens_total    INTEGER
    started_at      TEXT
    finished_at     TEXT
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

# DB lives next to ba_agent root
DB_PATH = Path(__file__).parent.parent / "maba_history.db"


def init_db() -> None:
    """Create tables if they don't exist yet."""
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript("""
            PRAGMA journal_mode=WAL;

            CREATE TABLE IF NOT EXISTS runs (
                run_id        TEXT PRIMARY KEY,
                project_name  TEXT NOT NULL,
                project_type  TEXT,
                priority      TEXT,
                client_name   TEXT,
                deadline      TEXT,
                status        TEXT DEFAULT 'queued',
                created_at    TEXT NOT NULL,
                updated_at    TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS agent_outputs (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id        TEXT NOT NULL REFERENCES runs(run_id),
                agent_name    TEXT NOT NULL,
                status        TEXT DEFAULT 'pending',
                output        TEXT,
                tokens_in     INTEGER DEFAULT 0,
                tokens_out    INTEGER DEFAULT 0,
                tokens_total  INTEGER DEFAULT 0,
                started_at    TEXT,
                finished_at   TEXT,
                UNIQUE(run_id, agent_name)
            );
        """)


@contextmanager
def get_db():
    """Yield a sqlite3 connection with row_factory set."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
