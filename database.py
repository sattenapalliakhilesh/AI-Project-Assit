"""SQLite database layer for AI Project Manager."""

import sqlite3
from datetime import datetime, date
from pathlib import Path
from typing import Optional

DB_PATH = Path.home() / ".ai_project_manager.db"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialize all database tables."""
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

        CREATE TABLE IF NOT EXISTS blockers (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id  INTEGER NOT NULL,
            task_id     INTEGER,
            title       TEXT NOT NULL,
            description TEXT,
            severity    TEXT DEFAULT 'medium',
            status      TEXT DEFAULT 'open',
            raised_by   TEXT,
            resolved_by TEXT,
            created_at  TEXT DEFAULT (datetime('now')),
            resolved_at TEXT,
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE CASCADE,
            FOREIGN KEY (task_id)    REFERENCES tasks(id)    ON DELETE SET NULL
        );

        CREATE TABLE IF NOT EXISTS meeting_notes (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id   INTEGER,
            title        TEXT NOT NULL,
            meeting_date TEXT,
            attendees    TEXT,
            notes        TEXT,
            action_items TEXT,
            created_at   TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (project_id) REFERENCES projects(id) ON DELETE SET NULL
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
            "SELECT * FROM projects WHERE status=? ORDER BY priority DESC, due_date ASC",
            (status,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM projects ORDER BY priority DESC, due_date ASC"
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
               priority: str = "", sprint_id: int = None,
               assignee: str = "") -> list[dict]:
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
    if assignee:
        clauses.append("assignee=?"); params.append(assignee)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = conn.execute(
        f"SELECT * FROM tasks {where} ORDER BY priority DESC, due_date ASC, created_at ASC",
        params,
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


# ──────────────────────────── Blockers ──────────────────────────────

def add_blocker(project_id: int, title: str, description: str = "",
                severity: str = "medium", raised_by: str = "",
                task_id: int = None) -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO blockers (project_id, task_id, title, description, severity, raised_by)
           VALUES (?,?,?,?,?,?)""",
        (project_id, task_id, title, description, severity, raised_by or None),
    )
    conn.commit()
    row = cursor.execute("SELECT * FROM blockers WHERE id=?", (cursor.lastrowid,)).fetchone()
    conn.close()
    return dict(row)


def list_blockers(project_id: int = None, status: str = "") -> list[dict]:
    conn = get_connection()
    clauses, params = [], []
    if project_id:
        clauses.append("project_id=?"); params.append(project_id)
    if status:
        clauses.append("status=?"); params.append(status)
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = conn.execute(
        f"SELECT * FROM blockers {where} ORDER BY severity DESC, created_at ASC", params
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def resolve_blocker(blocker_id: int, resolved_by: str = "") -> Optional[dict]:
    conn = get_connection()
    conn.execute(
        """UPDATE blockers SET status='resolved', resolved_by=?, resolved_at=datetime('now')
           WHERE id=?""",
        (resolved_by or None, blocker_id),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM blockers WHERE id=?", (blocker_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


# ──────────────────────────── Meeting Notes ─────────────────────────

def save_meeting_notes(title: str, notes: str, action_items: str = "",
                       meeting_date: str = "", attendees: str = "",
                       project_id: int = None) -> dict:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO meeting_notes
           (project_id, title, meeting_date, attendees, notes, action_items)
           VALUES (?,?,?,?,?,?)""",
        (project_id, title, meeting_date or date.today().isoformat(),
         attendees or None, notes, action_items or None),
    )
    conn.commit()
    row = cursor.execute(
        "SELECT * FROM meeting_notes WHERE id=?", (cursor.lastrowid,)
    ).fetchone()
    conn.close()
    return dict(row)


def list_meeting_notes(project_id: int = None) -> list[dict]:
    conn = get_connection()
    if project_id:
        rows = conn.execute(
            "SELECT * FROM meeting_notes WHERE project_id=? ORDER BY meeting_date DESC",
            (project_id,)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM meeting_notes ORDER BY meeting_date DESC"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ──────────────────────────── Analytics / Dashboard ─────────────────

def get_project_summary(project_id: int) -> dict:
    """Return a full summary dict for a project (used for status reports)."""
    project = get_project(project_id)
    if not project:
        return {}
    tasks = list_tasks(project_id=project_id)
    sprints = list_sprints(project_id=project_id)
    blockers = list_blockers(project_id=project_id, status="open")
    today_str = date.today().isoformat()

    status_counts: dict[str, int] = {}
    for t in tasks:
        status_counts[t["status"]] = status_counts.get(t["status"], 0) + 1

    overdue = [t for t in tasks
               if t.get("due_date") and t["due_date"] < today_str
               and t["status"] not in ("done",)]

    unassigned = [t for t in tasks
                  if not t.get("assignee") and t["status"] not in ("done",)]

    return {
        "project": project,
        "task_counts": {"total": len(tasks), "by_status": status_counts},
        "overdue_tasks": overdue,
        "unassigned_tasks": unassigned,
        "open_blockers": blockers,
        "sprints": sprints,
        "all_tasks": tasks,
    }


def get_full_dashboard() -> dict:
    """Aggregate health metrics across ALL active projects."""
    projects = list_projects(status="active")
    today_str = date.today().isoformat()
    dashboard = []

    total_overdue = 0
    total_open_blockers = 0

    for p in projects:
        tasks = list_tasks(project_id=p["id"])
        status_counts: dict[str, int] = {}
        for t in tasks:
            status_counts[t["status"]] = status_counts.get(t["status"], 0) + 1

        overdue = [t for t in tasks
                   if t.get("due_date") and t["due_date"] < today_str
                   and t["status"] not in ("done",)]

        open_blockers = list_blockers(project_id=p["id"], status="open")
        total_overdue += len(overdue)
        total_open_blockers += len(open_blockers)

        # Days until project due
        days_left = None
        if p.get("due_date"):
            try:
                delta = date.fromisoformat(p["due_date"]) - date.today()
                days_left = delta.days
            except ValueError:
                pass

        dashboard.append({
            "project": p,
            "task_counts": {"total": len(tasks), "by_status": status_counts},
            "overdue_task_count": len(overdue),
            "open_blocker_count": len(open_blockers),
            "days_until_due": days_left,
        })

    return {
        "summary": {
            "total_active_projects": len(projects),
            "total_overdue_tasks": total_overdue,
            "total_open_blockers": total_open_blockers,
        },
        "projects": dashboard,
    }


def get_upcoming_deadlines(days_ahead: int = 7) -> dict:
    """Return tasks and projects due within the next N days."""
    conn = get_connection()
    today_str = date.today().isoformat()
    cutoff = date.today().replace(
        day=min(date.today().day + days_ahead, 28)
    ).isoformat()
    # Use SQL date arithmetic for accuracy
    rows_tasks = conn.execute(
        """SELECT t.*, p.name as project_name
           FROM tasks t
           JOIN projects p ON p.id = t.project_id
           WHERE t.due_date BETWEEN ? AND ?
             AND t.status NOT IN ('done')
           ORDER BY t.due_date ASC""",
        (today_str, cutoff),
    ).fetchall()
    rows_projects = conn.execute(
        "SELECT * FROM projects WHERE due_date BETWEEN ? AND ? AND status='active' ORDER BY due_date ASC",
        (today_str, cutoff),
    ).fetchall()
    conn.close()
    return {
        "window_days": days_ahead,
        "tasks_due": [dict(r) for r in rows_tasks],
        "projects_due": [dict(r) for r in rows_projects],
    }


def get_workload_summary() -> dict:
    """Show how many open tasks each team member has across all projects."""
    conn = get_connection()
    rows = conn.execute(
        """SELECT assignee, status, COUNT(*) as count
           FROM tasks
           WHERE assignee IS NOT NULL AND status NOT IN ('done')
           GROUP BY assignee, status
           ORDER BY assignee, status""",
    ).fetchall()
    conn.close()

    workload: dict[str, dict] = {}
    for r in rows:
        name = r["assignee"]
        if name not in workload:
            workload[name] = {"total": 0, "by_status": {}}
        workload[name]["by_status"][r["status"]] = r["count"]
        workload[name]["total"] += r["count"]

    return {"team_workload": workload, "team_size": len(workload)}


def get_risk_summary() -> dict:
    """Identify at-risk items: overdue tasks, open blockers, projects nearing deadline."""
    today_str = date.today().isoformat()
    conn = get_connection()

    overdue_tasks = conn.execute(
        """SELECT t.*, p.name as project_name
           FROM tasks t JOIN projects p ON p.id = t.project_id
           WHERE t.due_date < ? AND t.status NOT IN ('done') AND p.status = 'active'
           ORDER BY t.due_date ASC""",
        (today_str,),
    ).fetchall()

    open_blockers = conn.execute(
        """SELECT b.*, p.name as project_name
           FROM blockers b JOIN projects p ON p.id = b.project_id
           WHERE b.status = 'open'
           ORDER BY b.severity DESC, b.created_at ASC""",
    ).fetchall()

    # Projects due in ≤ 3 days
    near_deadline = conn.execute(
        """SELECT *, julianday(due_date) - julianday('now') as days_left
           FROM projects
           WHERE due_date IS NOT NULL AND status = 'active'
             AND julianday(due_date) - julianday('now') <= 3
             AND julianday(due_date) - julianday('now') >= 0
           ORDER BY due_date ASC""",
    ).fetchall()

    # Tasks without assignees (open)
    unassigned = conn.execute(
        """SELECT t.*, p.name as project_name
           FROM tasks t JOIN projects p ON p.id = t.project_id
           WHERE t.assignee IS NULL AND t.status NOT IN ('done') AND p.status = 'active'
           ORDER BY t.priority DESC""",
    ).fetchall()
    conn.close()

    return {
        "overdue_tasks": [dict(r) for r in overdue_tasks],
        "open_blockers": [dict(r) for r in open_blockers],
        "projects_near_deadline": [dict(r) for r in near_deadline],
        "unassigned_tasks": [dict(r) for r in unassigned],
        "risk_counts": {
            "overdue_tasks": len(overdue_tasks),
            "open_blockers": len(open_blockers),
            "projects_near_deadline": len(near_deadline),
            "unassigned_tasks": len(unassigned),
        },
    }
