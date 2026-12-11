from ..db import row_to_dict
from ..errors import NotFound
from ..validation import Validator
from . import insert_row, update_row
from .projects import get_project

STATUSES = ("todo", "in_progress", "done")
PRIORITIES = ("low", "normal", "high")


def _validate(data, partial=False):
    v = Validator(data, partial=partial)
    v.text("title", required=True, max_len=200)
    v.text("notes", max_len=5000)
    v.choice("status", STATUSES)
    v.choice("priority", PRIORITIES)
    v.integer("estimate_minutes", minimum=0, maximum=100000)
    v.integer("sort_order", nullable=False)
    return v.result()


def list_tasks(conn, user_id, project_id):
    get_project(conn, user_id, project_id)  # 404 if missing or not owned
    rows = conn.execute(
        "SELECT * FROM tasks WHERE project_id = ? AND user_id = ? ORDER BY sort_order, id",
        (project_id, user_id),
    )
    return [row_to_dict(r) for r in rows]


def get_task(conn, user_id, task_id):
    row = conn.execute(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id)
    ).fetchone()
    if row is None:
        raise NotFound("Task not found.")
    return row_to_dict(row)


def create_task(conn, user_id, project_id, data):
    get_project(conn, user_id, project_id)
    values = _validate(data)
    if "sort_order" not in values:
        next_order = conn.execute(
            "SELECT COALESCE(MAX(sort_order), 0) + 1 FROM tasks WHERE project_id = ? AND user_id = ?",
            (project_id, user_id),
        ).fetchone()[0]
        values["sort_order"] = next_order
    values["project_id"] = project_id
    task_id = insert_row(conn, "tasks", user_id, values)
    return get_task(conn, user_id, task_id)


def update_task(conn, user_id, task_id, data):
    get_task(conn, user_id, task_id)
    values = _validate(data, partial=True)
    update_row(conn, "tasks", task_id, user_id, values)
    return get_task(conn, user_id, task_id)


def delete_task(conn, user_id, task_id):
    get_task(conn, user_id, task_id)
    conn.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", (task_id, user_id))
