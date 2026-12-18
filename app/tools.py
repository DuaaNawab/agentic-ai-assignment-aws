"""Tools (functions) that the AI agent can call."""
from datetime import datetime, timedelta, timezone

import db

PKT = timezone(timedelta(hours=5))  # Pakistan Standard Time

SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_current_date",
            "description": "Get today's date in Pakistan time. Use it to work out "
                           "dates such as 'tomorrow' or 'Friday'.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_task",
            "description": "Save a new assignment or task in the database.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Short task title"},
                    "course": {"type": "string", "description": "Course name (optional)"},
                    "due_date": {"type": "string", "description": "Due date as YYYY-MM-DD (optional)"},
                },
                "required": ["title"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": "List the saved tasks.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {"type": "string", "enum": ["pending", "done", "all"]},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "mark_task_done",
            "description": "Mark a task as done, using its id number.",
            "parameters": {
                "type": "object",
                "properties": {"task_id": {"type": "integer"}},
                "required": ["task_id"],
            },
        },
    },
]


def get_current_date():
    now = datetime.now(PKT)
    return {"today": now.strftime("%Y-%m-%d"), "weekday": now.strftime("%A")}


def add_task(title, course=None, due_date=None):
    title = (title or "").strip()[:200]
    if not title:
        return {"saved": False, "error": "Title is empty"}
    if due_date:
        try:
            datetime.strptime(due_date, "%Y-%m-%d")
        except ValueError:
            return {"saved": False, "error": "due_date must be YYYY-MM-DD"}
    else:
        due_date = None
    task_id = db.add_task(title, (course or None), due_date)
    return {"saved": True, "task_id": task_id}


def list_tasks(status="pending"):
    if status not in ("pending", "done", "all"):
        status = "pending"
    return {"tasks": db.list_tasks(status)}


def mark_task_done(task_id):
    title = db.mark_done(int(task_id))
    if title is None:
        return {"updated": False, "error": "No task with that id"}
    return {"updated": True, "task_id": int(task_id), "title": title}


FUNCTIONS = {
    "get_current_date": get_current_date,
    "add_task": add_task,
    "list_tasks": list_tasks,
    "mark_task_done": mark_task_done,
}


def run_tool(name, args):
    func = FUNCTIONS.get(name)
    if func is None:
        return {"error": "Unknown tool: " + str(name)}
    try:
        return func(**args)
    except TypeError:
        return {"error": "Wrong arguments for " + name}
    except Exception as exc:  # keep the agent alive if the database fails
        return {"error": type(exc).__name__}
