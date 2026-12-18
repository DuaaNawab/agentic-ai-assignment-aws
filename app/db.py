"""Database helpers. The app connects as the limited user agent_app."""
import os

import psycopg
from dotenv import load_dotenv

load_dotenv("/opt/agentapp/.env")


def get_conn():
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        sslmode="verify-full",
        sslrootcert=os.environ["DB_SSLROOTCERT"],
        connect_timeout=5,
    )


def ping():
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT 1")
        return cur.fetchone()[0] == 1


def add_task(title, course=None, due_date=None):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO tasks (title, course, due_date) "
            "VALUES (%s, %s, %s::date) RETURNING id",
            (title, course, due_date),
        )
        return cur.fetchone()[0]


def list_tasks(status="pending"):
    sql = "SELECT id, title, course, due_date, status FROM tasks"
    if status == "pending":
        sql += " WHERE status = 'Pending'"
    elif status == "done":
        sql += " WHERE status = 'Done'"
    sql += " ORDER BY due_date NULLS LAST, id LIMIT 50"
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()
    return [
        {
            "id": r[0],
            "title": r[1],
            "course": r[2],
            "due_date": str(r[3]) if r[3] else None,
            "status": r[4],
        }
        for r in rows
    ]


def mark_done(task_id):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "UPDATE tasks SET status = 'Done' WHERE id = %s RETURNING title",
            (task_id,),
        )
        row = cur.fetchone()
    return row[0] if row else None


def log_run(user_request, tool_used, tool_args, result):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO agent_runs (user_request, tool_used, tool_args, result) "
            "VALUES (%s, %s, %s, %s)",
            (user_request, tool_used, tool_args, result),
        )


def recent_runs(limit=20):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            "SELECT id, user_request, tool_used, tool_args, result, created_at "
            "FROM agent_runs ORDER BY id DESC LIMIT %s",
            (limit,),
        )
        rows = cur.fetchall()
    return [
        {
            "id": r[0],
            "user_request": r[1],
            "tool_used": r[2],
            "tool_args": r[3],
            "result": r[4],
            "created_at": r[5].isoformat(timespec="seconds"),
        }
        for r in rows
    ]
