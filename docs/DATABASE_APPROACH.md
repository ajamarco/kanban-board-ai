# Database Approach (Part 5)

## Goal

Define an SQLite schema that supports:

- multiple users (future-safe)
- one board per user for MVP
- ordered columns and ordered cards
- simple mapping to the existing frontend board shape

## Proposed Artifacts

- Primary schema artifact: `docs/kanban-db-schema.json`
- This document: implementation notes and migration approach

## Modeling Decisions

1. `users`

- Stores unique usernames.
- MVP seed includes `user`.

2. `boards`

- One board row per user in MVP.
- Enforced with `UNIQUE(user_id)`.

3. `columns`

- Belongs to a board.
- Uses `position` for left-to-right ordering.
- `UNIQUE(board_id, position)` prevents ordering collisions.

4. `cards`

- Belongs to a column.
- Uses `position` for top-to-bottom ordering.
- `UNIQUE(column_id, position)` prevents ordering collisions.

## Initialization Strategy (DB does not exist)

On backend startup:

1. Ensure `backend/data` directory exists.
2. Open SQLite DB file at `backend/data/pm.sqlite3`.
3. Enable foreign keys (`PRAGMA foreign_keys = ON`).
4. Run idempotent create statements (`IF NOT EXISTS`) for tables/indexes.
5. Seed default user + board + fixed columns when missing.

## Migration Strategy

- Use `PRAGMA user_version` to track schema version.
- Keep migrations incremental and forward-only for MVP.
- Apply pending migrations in ascending order at startup.
- For destructive changes later, create a backup before applying.

## Data Ownership Assumption

- MVP: exactly one board per user.
- Future: remove `UNIQUE(user_id)` in `boards` when multiple boards per user are introduced.

## API Mapping Note

The current frontend board model uses string IDs (for DnD). Backend can internally store integer IDs and map them to stable string IDs in API responses if needed.
