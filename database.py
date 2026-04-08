"""SQLite database layer for AI Project Manager."""

import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path.home() / ".ai_project_manager.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialize database tables."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS projects (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            description TEXT,
            status      TEXT DEFAULT 'active',
            priority    TEXT DEFAULT 'medium',
            due_date    TEXT,
            created_at  TEXT DEFAULT (datetime('now')),
            updated_at  TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id  INTEGER NOT NULL,
            sprint_id   INTEGER,
            title       TEXT NOT NULL,
            description TEXT,
            status      TEXT DEFAULT 'todo',
            priority    TEXT DEFAULT 'medium',
            assignee    TEXT,
            due_date    TEXT,
            created_at  TEXT DEFAULT (datetime('now')),
            updated_at  TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY (sprint_id)  REFERENCES sprints(id)  ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS sprints (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id  INTEGER NOT NULL,
            name        TEXT NOT NULL,
            goal        TEXT,
            status      TEXT DEFAULT 'planned',
            start_date  TEXT,
            end_date    TEXT,
            created_at  TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE
        );
    """)
    conn.commit()
    conn.close()


# ──────────────────────────── Projects ──────────────────────────────

def create_project(name: str, description: str = "", priority: str = "medium",
                   due_date: str = "") -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO projects (name, description, priority, due_date) VALUES (?,?,?,?)",
        (name, description, priority, due_date or None),
    )
    conn.commit()
    row = cursor.execute("SELECT * FROM projects WHERE id=?", (cursor.lastrowid,)).fetchone()
    conn.close()
    return dict(row)


def list_projects(status: str = "") -> list[dict]:
    conn = get_connection()
    if status:
        rows = conn.execute(
            "SELECT * FROM projects WHERE status=? ORDER BY created_at DESC", (status,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM projects ORDER BY created_at DESC"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_project(project_id: int) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_project(project_id: int, **kwargs) -> Optional[dict]:
    allowed = {"name", "description", "status", "priority", "due_date"}
    fields = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if not fields:
        return get_project(project_id)
    fields["updated_at"] = datetime.now().isoformat(sep=" ", timespec="seconds")
    set_clause = ", ".join(f"{k}=?" for k in fields)
    values = list(fields.values()) + [project_id]
    conn = get_connection()
    conn.execute(f"UPDATE projects SET {set_clause} WHERE id=?", values)
    conn.commit()
    row = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_project(project_id: int) -> bool:
    conn = get_connection()
    cur = conn.execute("DELETE FROM projects WHERE id=?", (project_id,))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


# ──────────────────────────── Tasks ─────────────────────────────────

def create_task(project_id: int, title: str, description: str = "",
                priority: str = "medium", assignee: str = "",
                due_date: str = "", sprint_id: int = None) -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO tasks (project_id, sprint_id, title, description,
                              priority, assignee, due_date)
           VALUES (?,?,?,?,?,?,?)""",
        (project_id, sprint_id, title, description, priority,
         assignee or None, due_date or None),
    )
    conn.commit()
    row = cursor.execute("SELECT * FROM tasks WHERE id=?", (cursor.lastrowid,)).fetchone()
    conn.close()
    return dict(row)


def list_tasks(project_id: int = None, status: str = "",
               priority: str = "", sprint_id: int = None) -> list[dict]:
    conn = get_connection()
    clauses, params = [], []
    if project_id:
        clauses.append("project_id=?"); params.append(project_id)
    if status:
        clauses.append("status=?"); params.append(status)
    if priority:
        clauses.append("priority=?"); params.append(priority)
    if sprint_id:
        clauses.append("sprint_id=?"); params.append(sprint_id)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = conn.execute(
        f"SELECT * FROM tasks {where} ORDER BY priority DESC, created_at ASC", params
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_task(task_id: int) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_task(task_id: int, **kwargs) -> Optional[dict]:
    allowed = {"title", "description", "status", "priority", "assignee",
               "due_date", "sprint_id"}
    fields = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if not fields:
        return get_task(task_id)
    fields["updated_at"] = datetime.now().isoformat(sep=" ", timespec="seconds")
    set_clause = ", ".join(f"{k}=?" for k in fields)
    values = list(fields.values()) + [task_id]
    conn = get_connection()
    conn.execute(f"UPDATE tasks SET {set_clause} WHERE id=?", values)
    conn.commit()
    row = conn.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def delete_task(task_id: int) -> bool:
    conn = get_connection()
    cur = conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


# ──────────────────────────── Sprints ───────────────────────────────

def create_sprint(project_id: int, name: str, goal: str = "",
                  start_date: str = "", end_date: str = "") -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO sprints (project_id, name, goal, start_date, end_date) VALUES (?,?,?,?,?)",
        (project_id, name, goal or None, start_date or None, end_date or None),
    )
    conn.commit()
    row = cursor.execute("SELECT * FROM sprints WHERE id=?", (cursor.lastrowid,)).fetchone()
    conn.close()
    return dict(row)


def list_sprints(project_id: int) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM sprints WHERE project_id=? ORDER BY created_at DESC", (project_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_sprint(sprint_id: int) -> Optional[dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM sprints WHERE id=?", (sprint_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_sprint(sprint_id: int, **kwargs) -> Optional[dict]:
    allowed = {"name", "goal", "status", "start_date", "end_date"}
    fields = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if not fields:
        return get_sprint(sprint_id)
    set_clause = ", ".join(f"{k}=?" for k in fields)
    values = list(fields.values()) + [sprint_id]
    conn = get_connection()
    conn.execute(f"UPDATE sprints SET {set_clause} WHERE id=?", values)
    conn.commit()
    row = conn.execute("SELECT * FROM sprints WHERE id=?", (sprint_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_project_summary(project_id: int) -> dict:
    """Return a full summary dict for a project (used for status reports)."""
    project = get_project(project_id)
    if not project:
        return {}
    tasks = list_tasks(project_id=project_id)
    sprints = list_sprints(project_id=project_id)

    status_counts: dict[str, int] = {}
    for t in tasks:
        status_counts[t["status"]] = status_counts.get(t["status"], 0) + 1

    return {
        "project": project,
        "task_counts": {
            "total": len(tasks),
            "by_status": status_counts,
        },
        "tasks": tasks,
        "sprints": sprints,
    }
