"""Tool definitions (JSON schemas) and dispatch for the AI Project Manager agent."""

import json
from typing import Any
import database as db

# ─────────────────────────── Schema definitions ──────────────────────────────

TOOLS = [
    # ── Projects ──────────────────────────────────────────────────────────────
    {
        "name": "create_project",
        "description": "Create a new project.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name":        {"type": "string", "description": "Project name"},
                "description": {"type": "string", "description": "What this project is about"},
                "priority":    {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                "due_date":    {"type": "string", "description": "Due date (YYYY-MM-DD)"},
            },
            "required": ["name"],
        },
    },
    {
        "name": "list_projects",
        "description": "List all projects, optionally filtered by status.",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {"type": "string",
                           "enum": ["active", "completed", "on_hold", "cancelled", ""],
                           "description": "Leave empty for all projects"},
            },
        },
    },
    {
        "name": "get_project",
        "description": "Get full details for a specific project by ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
            },
            "required": ["project_id"],
        },
    },
    {
        "name": "update_project",
        "description": "Update name, description, status, priority, or due date of a project.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id":  {"type": "integer"},
                "name":        {"type": "string"},
                "description": {"type": "string"},
                "status":      {"type": "string",
                                "enum": ["active", "completed", "on_hold", "cancelled"]},
                "priority":    {"type": "string",
                                "enum": ["low", "medium", "high", "critical"]},
                "due_date":    {"type": "string", "description": "YYYY-MM-DD"},
            },
            "required": ["project_id"],
        },
    },
    {
        "name": "delete_project",
        "description": "Permanently delete a project and all its tasks, sprints, and blockers.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
            },
            "required": ["project_id"],
        },
    },

    # ── Tasks ──────────────────────────────────────────────────────────────────
    {
        "name": "create_task",
        "description": "Create a new task inside a project.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id":  {"type": "integer"},
                "title":       {"type": "string"},
                "description": {"type": "string"},
                "priority":    {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                "assignee":    {"type": "string", "description": "Person responsible"},
                "due_date":    {"type": "string", "description": "YYYY-MM-DD"},
                "sprint_id":   {"type": "integer"},
            },
            "required": ["project_id", "title"],
        },
    },
    {
        "name": "list_tasks",
        "description": "List tasks filtered by project, status, priority, sprint, or assignee.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "status":     {"type": "string",
                               "enum": ["todo", "in_progress", "review", "done", ""]},
                "priority":   {"type": "string",
                               "enum": ["low", "medium", "high", "critical", ""]},
                "sprint_id":  {"type": "integer"},
                "assignee":   {"type": "string", "description": "Filter by assignee name"},
            },
        },
    },
    {
        "name": "get_task",
        "description": "Get full details of a single task.",
        "input_schema": {
            "type": "object",
            "properties": {"task_id": {"type": "integer"}},
            "required": ["task_id"],
        },
    },
    {
        "name": "update_task",
        "description": "Update a task's title, description, status, priority, assignee, due date, or sprint.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id":     {"type": "integer"},
                "title":       {"type": "string"},
                "description": {"type": "string"},
                "status":      {"type": "string",
                                "enum": ["todo", "in_progress", "review", "done"]},
                "priority":    {"type": "string",
                                "enum": ["low", "medium", "high", "critical"]},
                "assignee":    {"type": "string"},
                "due_date":    {"type": "string"},
                "sprint_id":   {"type": "integer"},
            },
            "required": ["task_id"],
        },
    },
    {
        "name": "delete_task",
        "description": "Delete a task permanently.",
        "input_schema": {
            "type": "object",
            "properties": {"task_id": {"type": "integer"}},
            "required": ["task_id"],
        },
    },

    # ── Sprints ────────────────────────────────────────────────────────────────
    {
        "name": "create_sprint",
        "description": "Create a sprint for a project.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "name":       {"type": "string", "description": "e.g. 'Sprint 1'"},
                "goal":       {"type": "string"},
                "start_date": {"type": "string", "description": "YYYY-MM-DD"},
                "end_date":   {"type": "string", "description": "YYYY-MM-DD"},
            },
            "required": ["project_id", "name"],
        },
    },
    {
        "name": "list_sprints",
        "description": "List all sprints for a project.",
        "input_schema": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
        },
    },
    {
        "name": "update_sprint",
        "description": "Update sprint name, goal, status, or dates.",
        "input_schema": {
            "type": "object",
            "properties": {
                "sprint_id":  {"type": "integer"},
                "name":       {"type": "string"},
                "goal":       {"type": "string"},
                "status":     {"type": "string", "enum": ["planned", "active", "completed"]},
                "start_date": {"type": "string"},
                "end_date":   {"type": "string"},
            },
            "required": ["sprint_id"],
        },
    },

    # ── Blockers ───────────────────────────────────────────────────────────────
    {
        "name": "add_blocker",
        "description": (
            "Record a blocker or impediment that is preventing progress on a project or task. "
            "Use this whenever the user mentions something is blocked, stuck, or waiting on something."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id":  {"type": "integer"},
                "title":       {"type": "string", "description": "Short description of the blocker"},
                "description": {"type": "string", "description": "Full details"},
                "severity":    {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                "raised_by":   {"type": "string", "description": "Who raised this blocker"},
                "task_id":     {"type": "integer", "description": "Related task ID if applicable"},
            },
            "required": ["project_id", "title"],
        },
    },
    {
        "name": "list_blockers",
        "description": "List open or all blockers, optionally filtered by project.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "status":     {"type": "string", "enum": ["open", "resolved", ""],
                               "description": "Leave empty for all"},
            },
        },
    },
    {
        "name": "resolve_blocker",
        "description": "Mark a blocker as resolved.",
        "input_schema": {
            "type": "object",
            "properties": {
                "blocker_id":   {"type": "integer"},
                "resolved_by":  {"type": "string"},
            },
            "required": ["blocker_id"],
        },
    },

    # ── Meeting Notes ──────────────────────────────────────────────────────────
    {
        "name": "save_meeting_notes",
        "description": (
            "Save meeting notes and extract action items. "
            "Use when the user pastes or dictates meeting notes, or wants to capture a meeting summary."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "title":        {"type": "string", "description": "Meeting title or topic"},
                "notes":        {"type": "string", "description": "Full meeting notes"},
                "action_items": {"type": "string",
                                 "description": "Comma-separated or newline-separated action items"},
                "meeting_date": {"type": "string", "description": "YYYY-MM-DD (defaults to today)"},
                "attendees":    {"type": "string", "description": "Comma-separated attendee names"},
                "project_id":   {"type": "integer", "description": "Link to a project if applicable"},
            },
            "required": ["title", "notes"],
        },
    },
    {
        "name": "list_meeting_notes",
        "description": "List saved meeting notes, optionally filtered by project.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
            },
        },
    },

    # ── Reports & Analytics ────────────────────────────────────────────────────
    {
        "name": "get_project_status_report",
        "description": (
            "Generate a detailed status report for a single project: "
            "task breakdown, overdue items, unassigned tasks, open blockers, and sprint status."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"project_id": {"type": "integer"}},
            "required": ["project_id"],
        },
    },
    {
        "name": "get_dashboard",
        "description": (
            "Get a full cross-project dashboard: health metrics for all active projects, "
            "total overdue tasks, open blockers, and project due dates at a glance."
        ),
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_risk_summary",
        "description": (
            "Identify all at-risk items across all projects: "
            "overdue tasks, open blockers, projects nearing deadline, and unassigned tasks."
        ),
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_upcoming_deadlines",
        "description": "Show all tasks and projects with deadlines in the next N days.",
        "input_schema": {
            "type": "object",
            "properties": {
                "days_ahead": {"type": "integer",
                               "description": "How many days ahead to look (default 7)"},
            },
        },
    },
    {
        "name": "get_workload_summary",
        "description": (
            "Show team workload: how many open tasks each person has, "
            "broken down by status. Useful for spotting overloaded team members."
        ),
        "input_schema": {"type": "object", "properties": {}},
    },
]


# ─────────────────────────── Dispatch ────────────────────────────────────────

def execute_tool(name: str, tool_input: dict) -> str:
    """Execute a tool call and return a JSON string result."""
    try:
        result = _dispatch(name, tool_input)
    except Exception as exc:
        result = {"error": str(exc)}
    return json.dumps(result, indent=2, default=str)


def _dispatch(name: str, inp: dict) -> Any:
    # ── Projects ──
    if name == "create_project":
        return db.create_project(
            name=inp["name"],
            description=inp.get("description", ""),
            priority=inp.get("priority", "medium"),
            due_date=inp.get("due_date", ""),
        )
    if name == "list_projects":
        projects = db.list_projects(status=inp.get("status", ""))
        return {"projects": projects, "count": len(projects)}
    if name == "get_project":
        p = db.get_project(inp["project_id"])
        return p if p else {"error": f"Project {inp['project_id']} not found"}
    if name == "update_project":
        pid = inp.pop("project_id")
        return db.update_project(pid, **inp) or {"error": f"Project {pid} not found"}
    if name == "delete_project":
        ok = db.delete_project(inp["project_id"])
        return {"success": ok, "message": "Project deleted" if ok else "Project not found"}

    # ── Tasks ──
    if name == "create_task":
        return db.create_task(
            project_id=inp["project_id"],
            title=inp["title"],
            description=inp.get("description", ""),
            priority=inp.get("priority", "medium"),
            assignee=inp.get("assignee", ""),
            due_date=inp.get("due_date", ""),
            sprint_id=inp.get("sprint_id"),
        )
    if name == "list_tasks":
        tasks = db.list_tasks(
            project_id=inp.get("project_id"),
            status=inp.get("status", ""),
            priority=inp.get("priority", ""),
            sprint_id=inp.get("sprint_id"),
            assignee=inp.get("assignee", ""),
        )
        return {"tasks": tasks, "count": len(tasks)}
    if name == "get_task":
        t = db.get_task(inp["task_id"])
        return t if t else {"error": f"Task {inp['task_id']} not found"}
    if name == "update_task":
        tid = inp.pop("task_id")
        return db.update_task(tid, **inp) or {"error": f"Task {tid} not found"}
    if name == "delete_task":
        ok = db.delete_task(inp["task_id"])
        return {"success": ok, "message": "Task deleted" if ok else "Task not found"}

    # ── Sprints ──
    if name == "create_sprint":
        return db.create_sprint(
            project_id=inp["project_id"],
            name=inp["name"],
            goal=inp.get("goal", ""),
            start_date=inp.get("start_date", ""),
            end_date=inp.get("end_date", ""),
        )
    if name == "list_sprints":
        sprints = db.list_sprints(inp["project_id"])
        return {"sprints": sprints, "count": len(sprints)}
    if name == "update_sprint":
        sid = inp.pop("sprint_id")
        return db.update_sprint(sid, **inp) or {"error": f"Sprint {sid} not found"}

    # ── Blockers ──
    if name == "add_blocker":
        return db.add_blocker(
            project_id=inp["project_id"],
            title=inp["title"],
            description=inp.get("description", ""),
            severity=inp.get("severity", "medium"),
            raised_by=inp.get("raised_by", ""),
            task_id=inp.get("task_id"),
        )
    if name == "list_blockers":
        blockers = db.list_blockers(
            project_id=inp.get("project_id"),
            status=inp.get("status", ""),
        )
        return {"blockers": blockers, "count": len(blockers)}
    if name == "resolve_blocker":
        b = db.resolve_blocker(inp["blocker_id"], inp.get("resolved_by", ""))
        return b if b else {"error": f"Blocker {inp['blocker_id']} not found"}

    # ── Meeting Notes ──
    if name == "save_meeting_notes":
        return db.save_meeting_notes(
            title=inp["title"],
            notes=inp["notes"],
            action_items=inp.get("action_items", ""),
            meeting_date=inp.get("meeting_date", ""),
            attendees=inp.get("attendees", ""),
            project_id=inp.get("project_id"),
        )
    if name == "list_meeting_notes":
        notes = db.list_meeting_notes(project_id=inp.get("project_id"))
        return {"meeting_notes": notes, "count": len(notes)}

    # ── Reports & Analytics ──
    if name == "get_project_status_report":
        return db.get_project_summary(inp["project_id"])
    if name == "get_dashboard":
        return db.get_full_dashboard()
    if name == "get_risk_summary":
        return db.get_risk_summary()
    if name == "get_upcoming_deadlines":
        return db.get_upcoming_deadlines(days_ahead=inp.get("days_ahead", 7))
    if name == "get_workload_summary":
        return db.get_workload_summary()

    return {"error": f"Unknown tool: {name}"}
