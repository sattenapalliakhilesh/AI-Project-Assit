"""Tool definitions (JSON schemas) and dispatch for the AI Project Manager agent."""

import json
from typing import Any
import database as db

# ─────────────────────────── Schema definitions ──────────────────────────────

TOOLS = [
    {
        "name": "create_project",
        "description": "Create a new project.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name":        {"type": "string", "description": "Project name"},
                "description": {"type": "string", "description": "What this project is about"},
                "priority":    {"type": "string", "enum": ["low", "medium", "high", "critical"],
                                "description": "Project priority"},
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
                           "description": "Filter by status (leave empty for all)"},
            },
        },
    },
    {
        "name": "get_project",
        "description": "Get full details for a specific project by ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer", "description": "Project ID"},
            },
            "required": ["project_id"],
        },
    },
    {
        "name": "update_project",
        "description": "Update fields of an existing project.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id":  {"type": "integer", "description": "Project ID to update"},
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
        "description": "Permanently delete a project and all its tasks and sprints.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
            },
            "required": ["project_id"],
        },
    },
    # ── Tasks ──
    {
        "name": "create_task",
        "description": "Create a new task inside a project.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id":  {"type": "integer", "description": "Parent project ID"},
                "title":       {"type": "string",  "description": "Short task title"},
                "description": {"type": "string",  "description": "Detailed description"},
                "priority":    {"type": "string",  "enum": ["low", "medium", "high", "critical"]},
                "assignee":    {"type": "string",  "description": "Person responsible"},
                "due_date":    {"type": "string",  "description": "YYYY-MM-DD"},
                "sprint_id":   {"type": "integer", "description": "Assign to a sprint"},
            },
            "required": ["project_id", "title"],
        },
    },
    {
        "name": "list_tasks",
        "description": "List tasks, optionally filtered by project, status, priority or sprint.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "status":     {"type": "string",
                               "enum": ["todo", "in_progress", "review", "done", ""]},
                "priority":   {"type": "string",
                               "enum": ["low", "medium", "high", "critical", ""]},
                "sprint_id":  {"type": "integer"},
            },
        },
    },
    {
        "name": "get_task",
        "description": "Get full details of a single task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_id": {"type": "integer"},
            },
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
            "properties": {
                "task_id": {"type": "integer"},
            },
            "required": ["task_id"],
        },
    },
    # ── Sprints ──
    {
        "name": "create_sprint",
        "description": "Create a sprint for a project.",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
                "name":       {"type": "string", "description": "e.g. 'Sprint 1'"},
                "goal":       {"type": "string", "description": "Sprint goal"},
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
            "properties": {
                "project_id": {"type": "integer"},
            },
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
                "status":     {"type": "string",
                               "enum": ["planned", "active", "completed"]},
                "start_date": {"type": "string"},
                "end_date":   {"type": "string"},
            },
            "required": ["sprint_id"],
        },
    },
    # ── Reports ──
    {
        "name": "get_project_status_report",
        "description": (
            "Generate a full status report for a project: task counts by status, "
            "sprint list, overdue items, and high-priority open tasks."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "integer"},
            },
            "required": ["project_id"],
        },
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

    if name == "get_project_status_report":
        return db.get_project_summary(inp["project_id"])

    return {"error": f"Unknown tool: {name}"}
