"""SQLite repository with per-user isolation, indexes and pagination."""
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator, Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 email TEXT NOT NULL UNIQUE COLLATE NOCASE,
 password_hash TEXT NOT NULL,
 created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 title TEXT NOT NULL CHECK(length(title) BETWEEN 1 AND 100),
 description TEXT CHECK(description IS NULL OR length(description) <= 500),
 status TEXT NOT NULL DEFAULT 'todo' CHECK(status IN ('todo','in_progress','done')),
 priority TEXT NOT NULL DEFAULT 'medium' CHECK(priority IN ('low','medium','high')),
 due_date TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
);
"""
PRIORITY_RANK = "CASE priority WHEN 'high' THEN 3 WHEN 'medium' THEN 2 ELSE 1 END"
UPDATABLE = {"title", "description", "status", "priority", "due_date"}

def _now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")

def _task(row):
    data = dict(row)
    data.pop("user_id", None)
    return data

class TaskRepository:
    def __init__(self, db_path): self.db_path = db_path

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=15000")
        try:
            with conn: yield conn
        finally: conn.close()

    def init(self):
        with self._conn() as c:
            c.executescript(SCHEMA)
            cols = {r["name"] for r in c.execute("PRAGMA table_info(tasks)")}
            if "user_id" not in cols:
                c.execute("ALTER TABLE tasks ADD COLUMN user_id INTEGER REFERENCES users(id)")
                c.execute("INSERT INTO users(email,password_hash,created_at) VALUES(?,?,?)",
                          ("legacy@local.invalid","disabled",_now()))
                uid = c.execute("SELECT id FROM users WHERE email='legacy@local.invalid'").fetchone()[0]
                c.execute("UPDATE tasks SET user_id=? WHERE user_id IS NULL",(uid,))
                c.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user_created ON tasks(user_id,created_at DESC,id DESC)")
                c.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user_status ON tasks(user_id,status,created_at DESC)")
                c.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user_due ON tasks(user_id,due_date)")
            else:
                c.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user_created ON tasks(user_id,created_at DESC,id DESC)")
                c.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user_status ON tasks(user_id,status,created_at DESC)")
                c.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user_due ON tasks(user_id,due_date)")

    def create_user(self,email,password_hash):
        with self._conn() as c:
            cur=c.execute("INSERT INTO users(email,password_hash,created_at) VALUES(?,?,?)",(email.lower(),password_hash,_now()))
            new_id=cur.lastrowid
            # Transfer pre-authentication tasks to the first real account, then remove the disabled owner.
            legacy=c.execute("SELECT id FROM users WHERE email='legacy@local.invalid'").fetchone()
            if legacy:
                c.execute("UPDATE tasks SET user_id=? WHERE user_id=?",(new_id,legacy["id"]))
                c.execute("DELETE FROM users WHERE id=?",(legacy["id"],))
            return dict(c.execute("SELECT id,email FROM users WHERE id=?",(new_id,)).fetchone())

    def get_user_by_email(self,email):
        with self._conn() as c:
            row=c.execute("SELECT * FROM users WHERE email=? COLLATE NOCASE",(email,)).fetchone()
            return dict(row) if row else None

    def get_user(self,user_id):
        with self._conn() as c:
            row=c.execute("SELECT id,email FROM users WHERE id=?",(user_id,)).fetchone()
            return dict(row) if row else None

    def create(self,user_id,data):
        now=_now()
        with self._conn() as c:
            cur=c.execute("INSERT INTO tasks(user_id,title,description,status,priority,due_date,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                (user_id,data["title"],data["description"],data["status"],data["priority"],data["due_date"],now,now))
            return _task(c.execute("SELECT * FROM tasks WHERE id=? AND user_id=?",(cur.lastrowid,user_id)).fetchone())

    def get(self,task_id,user_id):
        with self._conn() as c:
            row=c.execute("SELECT * FROM tasks WHERE id=? AND user_id=?",(task_id,user_id)).fetchone()
            return _task(row) if row else None

    def list_tasks(self,user_id,status=None,sort_by=None,direction="asc",search=None,limit=50,offset=0):
        where=["user_id=?"]; params=[user_id]
        if status: where.append("status=?"); params.append(status)
        if search:
            esc=search.replace("\\","\\\\").replace("%","\\%").replace("_","\\_")
            where.append("(title LIKE ? ESCAPE '\\' OR description LIKE ? ESCAPE '\\')")
            params.extend([f"%{esc}%",f"%{esc}%"])
        clause=" WHERE "+" AND ".join(where)
        d="DESC" if direction=="desc" else "ASC"
        if sort_by=="dueDate": order=f" ORDER BY due_date IS NULL,due_date {d},id"
        elif sort_by=="priority": order=f" ORDER BY {PRIORITY_RANK} {d},due_date IS NULL,due_date,id"
        else: order=" ORDER BY created_at DESC,id DESC"
        with self._conn() as c:
            total=c.execute("SELECT COUNT(*) FROM tasks"+clause,params).fetchone()[0]
            rows=c.execute("SELECT * FROM tasks"+clause+order+" LIMIT ? OFFSET ?",(*params,limit,offset)).fetchall()
            return {"items":[_task(x) for x in rows],"total":total,"limit":limit,"offset":offset}

    def update(self,task_id,user_id,changes):
        changes={k:v for k,v in changes.items() if k in UPDATABLE}
        if not changes: return self.get(task_id,user_id)
        with self._conn() as c:
            cur=c.execute("UPDATE tasks SET "+", ".join(f"{k}=?" for k in changes)+",updated_at=? WHERE id=? AND user_id=?",
                (*changes.values(),_now(),task_id,user_id))
            if not cur.rowcount: return None
            return _task(c.execute("SELECT * FROM tasks WHERE id=? AND user_id=?",(task_id,user_id)).fetchone())

    def delete(self,task_id,user_id):
        with self._conn() as c:
            return c.execute("DELETE FROM tasks WHERE id=? AND user_id=?",(task_id,user_id)).rowcount>0
