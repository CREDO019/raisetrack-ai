"""SQLite storage for anonymous event metadata only."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

from app.models.schemas import RaiseEventMetadata


class StorageError(RuntimeError):
    """Raised when metadata storage cannot complete an operation."""


class StorageService:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self._connection: sqlite3.Connection | None = None

    def initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS event_metadata (
                event_id TEXT PRIMARY KEY,
                zone_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                observed_at TEXT NOT NULL,
                raise_count INTEGER,
                source TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.commit()
        self._connection = connection

    def record_event(self, event: RaiseEventMetadata) -> None:
        connection = self._require_connection()
        connection.execute(
            """
            INSERT OR IGNORE INTO event_metadata (
                event_id, zone_id, event_type, observed_at, raise_count, source
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                event.event_id,
                event.zone_id,
                event.event_type,
                event.observed_at.isoformat(),
                event.raise_count,
                event.source,
            ),
        )
        connection.commit()

    def list_events(self, limit: int = 100) -> list[RaiseEventMetadata]:
        if limit <= 0:
            raise StorageError("limit must be greater than zero.")

        connection = self._require_connection()
        rows = connection.execute(
            """
            SELECT event_id, zone_id, event_type, observed_at, raise_count, source
            FROM event_metadata
            ORDER BY observed_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        return [
            RaiseEventMetadata(
                event_id=row["event_id"],
                zone_id=row["zone_id"],
                event_type=row["event_type"],
                observed_at=datetime.fromisoformat(row["observed_at"]),
                raise_count=row["raise_count"],
                source=row["source"],
            )
            for row in rows
        ]

    def is_available(self) -> bool:
        return self._connection is not None

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None

    def _require_connection(self) -> sqlite3.Connection:
        if self._connection is None:
            raise StorageError("Storage service has not been initialized.")
        return self._connection
