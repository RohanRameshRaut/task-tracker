"""All SQL lives here. Routes never touch the database directly."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL CHECK (length(title) BETWEEN 1 AND 100),
    description TEXT CHECK (description IS NULL OR length(description) <= 500),
    status      TEXT NOT NULL DEFAULT 'todo' CHECK (status IN ('todo','in_progress','done')),
    priority    TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('low','medium','high')),
    due_date    TEXT,
    created_at  TEXT NOT NULL,
    updated_at  TEXT NOT NULL
);
"""

# Explicit ranking: high > medium > low (alphabetical order would be wrong).
PRIORITY_RANK = "CASE priority WHEN 'high' THEN 3 WHEN 'medium' THEN 2 ELSE 1 END"
UPDATABLE = {"title", "description", "status", "priority", "due_date"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


class TaskRepository:
    def __init__(self, db_path: str):
        self.db_path = db_path

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            with conn:  # commit on success, rollback on error
                yield conn
        finally:
            conn.close()

    def init(self) -> None:
        with self._conn() as c:
            c.executescript(SCHEMA)

    def create(self, data: dict[str, Any]) -> dict[str, Any]:
        now = _now()
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO tasks (title, description, status, priority, due_date, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (data["title"], data["description"], data["status"], data["priority"],
                 data["due_date"], now, now),
            )
            return dict(c.execute("SELECT * FROM tasks WHERE id = ?", (cur.lastrowid,)).fetchone())

    def get(self, task_id: int) -> Optional[dict[str, Any]]:
        with self._conn() as c:
            row = c.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
            return dict(row) if row else None

    def list_tasks(self, status: Optional[str] = None, sort_by: Optional[str] = None,
                   direction: str = "asc", search: Optional[str] = None) -> list[dict[str, Any]]:
        sql, params, where = "SELECT * FROM tasks", [], []
        if status:
            where.append("status = ?")
            params.append(status)
        if search:
            # Case-insensitive substring match on title or description.
            # Escape LIKE wildcards so a typed "%" or "_" is matched literally.
            escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            where.append("(title LIKE ? ESCAPE '\\' OR description LIKE ? ESCAPE '\\')")
            params += [f"%{escaped}%", f"%{escaped}%"]
        if where:
            sql += " WHERE " + " AND ".join(where)
        d = "DESC" if direction == "desc" else "ASC"  # whitelisted, never user text
        if sort_by == "dueDate":
            # "due_date IS NULL" sorts tasks without a date last in BOTH directions.
            sql += f" ORDER BY due_date IS NULL, due_date {d}, id"
        elif sort_by == "priority":
            sql += f" ORDER BY {PRIORITY_RANK} {d}, due_date IS NULL, due_date, id"
        else:
            sql += " ORDER BY created_at DESC, id DESC"
        with self._conn() as c:
            return [dict(r) for r in c.execute(sql, params).fetchall()]

    def update(self, task_id: int, changes: dict[str, Any]) -> Optional[dict[str, Any]]:
        changes = {k: v for k, v in changes.items() if k in UPDATABLE}
        with self._conn() as c:
            if c.execute("SELECT 1 FROM tasks WHERE id = ?", (task_id,)).fetchone() is None:
                return None
            sets = ", ".join(f"{k} = ?" for k in changes) + ", updated_at = ?"
            c.execute(f"UPDATE tasks SET {sets} WHERE id = ?", (*changes.values(), _now(), task_id))
            return dict(c.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone())

    def delete(self, task_id: int) -> bool:
        with self._conn() as c:
            return c.execute("DELETE FROM tasks WHERE id = ?", (task_id,)).rowcount > 0
