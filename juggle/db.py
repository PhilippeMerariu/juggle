"""SQLite connection handling and a minimal, append-only migration runner."""

import os
import re
import sqlite3
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).parent / "migrations"
_VERSION_RE = re.compile(r"^\d{4}_[a-z0-9_]+$")


def default_db_path():
    base = os.environ.get("XDG_DATA_HOME") or os.path.join(
        os.path.expanduser("~"), ".local", "share"
    )
    return os.path.join(base, "juggle", "juggle.db")


def connect(path):
    """Open a connection with dict-like rows and foreign keys enforced."""
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def applied_migrations(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations ("
        " version TEXT PRIMARY KEY,"
        " applied_at TEXT NOT NULL DEFAULT (datetime('now')))"
    )
    return {row[0] for row in conn.execute("SELECT version FROM schema_migrations")}


def migrate(conn, migrations_dir=MIGRATIONS_DIR):
    """Apply pending .sql migrations in filename order. Returns the versions applied."""
    done = applied_migrations(conn)
    newly_applied = []
    for path in sorted(Path(migrations_dir).glob("*.sql")):
        version = path.stem
        if version in done:
            continue
        if not _VERSION_RE.match(version):
            raise ValueError("Bad migration file name: %s" % path.name)
        sql = path.read_text(encoding="utf-8")
        try:
            conn.executescript(
                "BEGIN;\n%s\nINSERT INTO schema_migrations(version) VALUES ('%s');\nCOMMIT;"
                % (sql, version)
            )
        except Exception:
            if conn.in_transaction:
                conn.rollback()
            raise
        newly_applied.append(version)
    return newly_applied


def row_to_dict(row):
    return dict(row) if row is not None else None


def rows_to_dicts(rows):
    return [dict(r) for r in rows]
