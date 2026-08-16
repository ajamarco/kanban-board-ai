from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_DB_PATH = ROOT_DIR / "backend" / "data" / "pm.sqlite3"
SCHEMA_VERSION = 1

DEFAULT_COLUMNS: list[tuple[str, str]] = [
    ("col-backlog", "Backlog"),
    ("col-discovery", "Discovery"),
    ("col-progress", "In Progress"),
    ("col-review", "Review"),
    ("col-done", "Done"),
]

DEFAULT_CARDS: list[dict[str, str]] = [
    {
        "id": "card-1",
        "column": "col-backlog",
        "title": "Align roadmap themes",
        "details": "Draft quarterly themes with impact statements and metrics.",
    },
    {
        "id": "card-2",
        "column": "col-backlog",
        "title": "Gather customer signals",
        "details": "Review support tags, sales notes, and churn feedback.",
    },
    {
        "id": "card-3",
        "column": "col-discovery",
        "title": "Prototype analytics view",
        "details": "Sketch initial dashboard layout and key drill-downs.",
    },
    {
        "id": "card-4",
        "column": "col-progress",
        "title": "Refine status language",
        "details": "Standardize column labels and tone across the board.",
    },
    {
        "id": "card-5",
        "column": "col-progress",
        "title": "Design card layout",
        "details": "Add hierarchy and spacing for scanning dense lists.",
    },
    {
        "id": "card-6",
        "column": "col-review",
        "title": "QA micro-interactions",
        "details": "Verify hover, focus, and loading states.",
    },
    {
        "id": "card-7",
        "column": "col-done",
        "title": "Ship marketing page",
        "details": "Final copy approved and asset pack delivered.",
    },
    {
        "id": "card-8",
        "column": "col-done",
        "title": "Close onboarding sprint",
        "details": "Document release notes and share internally.",
    },
]


def get_db_path() -> Path:
    configured = os.getenv("PM_DB_PATH")
    return Path(configured) if configured else DEFAULT_DB_PATH


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or get_db_path()
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database(db_path: Path | None = None) -> None:
    path = db_path or get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    with connect(path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS boards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL UNIQUE,
                name TEXT NOT NULL DEFAULT 'My Board',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS columns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                board_id INTEGER NOT NULL,
                slug TEXT NOT NULL,
                title TEXT NOT NULL,
                position INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(board_id, slug),
                UNIQUE(board_id, position),
                FOREIGN KEY(board_id) REFERENCES boards(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                board_id INTEGER NOT NULL,
                column_id INTEGER NOT NULL,
                external_id TEXT NOT NULL,
                title TEXT NOT NULL,
                details TEXT NOT NULL DEFAULT '',
                position INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(board_id, external_id),
                UNIQUE(column_id, position),
                FOREIGN KEY(board_id) REFERENCES boards(id) ON DELETE CASCADE,
                FOREIGN KEY(column_id) REFERENCES columns(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_columns_board_order
                ON columns(board_id, position);
            CREATE INDEX IF NOT EXISTS idx_cards_column_order
                ON cards(column_id, position);
            """
        )

        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version < SCHEMA_VERSION:
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def _ensure_user_and_board(conn: sqlite3.Connection, username: str) -> int:
    user_row = conn.execute(
        "SELECT id FROM users WHERE username = ?", (username,)
    ).fetchone()
    if user_row is None:
        cursor = conn.execute("INSERT INTO users (username) VALUES (?)", (username,))
        user_id = int(cursor.lastrowid)
    else:
        user_id = int(user_row["id"])

    board_row = conn.execute(
        "SELECT id FROM boards WHERE user_id = ?", (user_id,)
    ).fetchone()
    if board_row is None:
        cursor = conn.execute("INSERT INTO boards (user_id, name) VALUES (?, ?)", (user_id, "My Board"))
        board_id = int(cursor.lastrowid)
    else:
        board_id = int(board_row["id"])

    column_count = conn.execute(
        "SELECT COUNT(1) FROM columns WHERE board_id = ?", (board_id,)
    ).fetchone()[0]

    if column_count == 0:
        column_id_by_slug: dict[str, int] = {}

        for position, (slug, title) in enumerate(DEFAULT_COLUMNS):
            cursor = conn.execute(
                "INSERT INTO columns (board_id, slug, title, position) VALUES (?, ?, ?, ?)",
                (board_id, slug, title, position),
            )
            column_id_by_slug[slug] = int(cursor.lastrowid)

        card_position_by_column: dict[str, int] = {
            slug: 0 for slug, _ in DEFAULT_COLUMNS
        }

        for card in DEFAULT_CARDS:
            slug = card["column"]
            position = card_position_by_column[slug]
            card_position_by_column[slug] = position + 1
            conn.execute(
                """
                INSERT INTO cards (board_id, column_id, external_id, title, details, position)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    board_id,
                    column_id_by_slug[slug],
                    card["id"],
                    card["title"],
                    card["details"],
                    position,
                ),
            )

    return board_id


def _build_board_payload(conn: sqlite3.Connection, board_id: int) -> dict[str, Any]:
    column_rows = conn.execute(
        "SELECT id, slug, title FROM columns WHERE board_id = ? ORDER BY position ASC",
        (board_id,),
    ).fetchall()

    columns_payload: list[dict[str, Any]] = []
    cards_payload: dict[str, dict[str, str]] = {}

    for column_row in column_rows:
        column_id = int(column_row["id"])
        card_rows = conn.execute(
            """
            SELECT external_id, title, details
            FROM cards
            WHERE column_id = ?
            ORDER BY position ASC
            """,
            (column_id,),
        ).fetchall()

        card_ids: list[str] = []
        for card_row in card_rows:
            external_id = str(card_row["external_id"])
            card_ids.append(external_id)
            cards_payload[external_id] = {
                "id": external_id,
                "title": str(card_row["title"]),
                "details": str(card_row["details"]),
            }

        columns_payload.append(
            {
                "id": str(column_row["slug"]),
                "title": str(column_row["title"]),
                "cardIds": card_ids,
            }
        )

    return {"columns": columns_payload, "cards": cards_payload}


def get_board(username: str, db_path: Path | None = None) -> dict[str, Any]:
    path = db_path or get_db_path()
    initialize_database(path)

    with connect(path) as conn:
        with conn:
            board_id = _ensure_user_and_board(conn, username)
        return _build_board_payload(conn, board_id)


def replace_board(username: str, board: dict[str, Any], db_path: Path | None = None) -> dict[str, Any]:
    path = db_path or get_db_path()
    initialize_database(path)

    with connect(path) as conn:
        with conn:
            board_id = _ensure_user_and_board(conn, username)

            conn.execute("DELETE FROM cards WHERE board_id = ?", (board_id,))
            conn.execute("DELETE FROM columns WHERE board_id = ?", (board_id,))

            column_id_by_slug: dict[str, int] = {}

            for column_position, column in enumerate(board["columns"]):
                cursor = conn.execute(
                    "INSERT INTO columns (board_id, slug, title, position) VALUES (?, ?, ?, ?)",
                    (board_id, column["id"], column["title"], column_position),
                )
                column_id_by_slug[column["id"]] = int(cursor.lastrowid)

            for column in board["columns"]:
                slug = column["id"]
                for card_position, card_id in enumerate(column["cardIds"]):
                    card = board["cards"][card_id]
                    conn.execute(
                        """
                        INSERT INTO cards (board_id, column_id, external_id, title, details, position)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            board_id,
                            column_id_by_slug[slug],
                            card_id,
                            card["title"],
                            card["details"],
                            card_position,
                        ),
                    )

        return _build_board_payload(conn, board_id)
