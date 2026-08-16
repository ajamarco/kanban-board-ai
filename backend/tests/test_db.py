from __future__ import annotations

import sqlite3
from pathlib import Path

from app.kanban_db import initialize_database


def test_initialize_database_creates_sqlite_file_and_tables(tmp_path: Path) -> None:
    db_path = tmp_path / "pm-test.sqlite3"

    initialize_database(db_path)

    assert db_path.exists()

    with sqlite3.connect(db_path) as conn:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        ).fetchall()

    table_names = {row[0] for row in rows}

    assert "users" in table_names
    assert "boards" in table_names
    assert "columns" in table_names
    assert "cards" in table_names
