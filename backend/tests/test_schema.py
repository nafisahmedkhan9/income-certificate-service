"""The migrated database must match the design contract and the ORM models."""

import re
import sqlite3
from datetime import datetime

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.config import BACKEND_DIR
from app.models import Base, User

SCHEMA_SQL = BACKEND_DIR.parent / "docs" / "schema.sql"


def _normalize(sql: str) -> str:
    sql = re.sub(r"--[^\n]*", "", sql)
    return re.sub(r"[\s\"]+", "", sql).lower()


def _checks(sql: str) -> list[str]:
    sql = _normalize(sql)
    found = []
    for match in re.finditer(r"check\(", sql):
        depth, end = 1, match.end()
        while depth:
            depth += {"(": 1, ")": -1}.get(sql[end], 0)
            end += 1
        found.append(sql[match.end() : end - 1])
    return sorted(found)


def _describe(connection: sqlite3.Connection) -> dict:
    result = {}
    rows = connection.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%' AND name <> 'alembic_version'"
    ).fetchall()
    for table, sql in rows:
        columns = {
            name: (type_, bool(notnull or pk), default, pk)
            for _, name, type_, notnull, default, pk in connection.execute(
                f"PRAGMA table_info({table})"
            )
        }
        indexes = set()
        for _, name, unique, _origin, partial in connection.execute(f"PRAGMA index_list({table})"):
            keys = tuple(r[2] for r in connection.execute(f"PRAGMA index_info({name})"))
            label = None if name.startswith("sqlite_") else name
            indexes.add((label, unique, partial, keys))
        foreign_keys = {
            (r[3], r[2], r[4], r[6]) for r in connection.execute(f"PRAGMA foreign_key_list({table})")
        }
        result[table] = {
            "columns": columns,
            "indexes": indexes,
            "foreign_keys": foreign_keys,
            "checks": _checks(sql),
            "autoincrement": "autoincrement" in _normalize(sql),
            "nocase": "collatenocase" in _normalize(sql) or 'collate"nocase"' in sql.lower(),
        }
    result["named"] = {
        name: _normalize(sql)
        for name, sql in connection.execute(
            "SELECT name, sql FROM sqlite_master WHERE sql IS NOT NULL AND "
            "(type='trigger' OR (type='index' AND sql LIKE '%WHERE%'))"
        )
    }
    return result


def test_migration_matches_design_contract(database):
    reference = sqlite3.connect(":memory:")
    reference.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))
    actual = sqlite3.connect(database.path)
    try:
        assert _describe(actual) == _describe(reference)
    finally:
        actual.close()
        reference.close()


def test_models_match_migration(database):
    with database.engine.connect() as connection:
        assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []


def test_connection_pragmas(database):
    with database.engine.connect() as connection:
        assert connection.scalar(text("PRAGMA foreign_keys")) == 1
        assert connection.scalar(text("PRAGMA journal_mode")) == "wal"
        assert connection.scalar(text("PRAGMA busy_timeout")) == 5000


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE workflow_events SET remarks = 'changed'",
        "DELETE FROM workflow_events",
        "DELETE FROM applications",
        "UPDATE applications SET status = 'resubmitted' WHERE status = 'submitted'",
        "UPDATE applications SET status = 'approved' WHERE status = 'submitted'",
        "UPDATE applications SET annual_family_income = -1",
        "UPDATE applications SET income_year = '2025'",
        "UPDATE users SET role = 'admin'",
        "UPDATE application_assignments SET is_active = 1, ended_at = NULL",
        "UPDATE application_corrections SET resubmitted_at = NULL",
        "UPDATE documents SET verification_status = 'invalid', remarks = ' '",
        "UPDATE documents SET verification_status = 'verified' WHERE stored_name IS NULL",
        "INSERT INTO family_members (application_id, name, relationship) VALUES (9999, 'x', 'self')",
    ],
)
def test_database_rejects_invalid_changes(database, sql):
    with database.write_session() as db, pytest.raises(IntegrityError):
        db.execute(text(sql))


def test_naive_datetimes_are_refused(database):
    with database.write_session() as db:
        db.add(User(name="x", email="x@y.z", password_hash="h", role="clerk",
                    created_at=datetime(2026, 1, 1)))
        with pytest.raises(Exception, match="Naive datetimes"):
            db.flush()


def test_write_sessions_take_the_lock_immediately(database):
    other = sqlite3.connect(database.path, timeout=0, isolation_level=None)
    try:
        with database.write_session() as db:
            db.execute(text("SELECT 1"))  # no write yet
            with pytest.raises(sqlite3.OperationalError, match="locked"):
                other.execute("BEGIN IMMEDIATE")
            assert other.execute("SELECT count(*) FROM users").fetchone() == (3,)  # reads continue
        other.execute("BEGIN IMMEDIATE")  # released
    finally:
        other.close()
