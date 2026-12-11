from ..db import row_to_dict
from ..errors import NotFound, ValidationError
from ..validation import Validator
from . import insert_row, update_row

STATUSES = ("planned", "active", "on_hold", "completed", "cancelled")


def _validate(data, partial=False):
    v = Validator(data, partial=partial)
    v.integer("client_id", required=True, minimum=1, nullable=False)
    v.text("name", required=True, max_len=120)
    v.text("description", max_len=5000)
    v.choice("status", STATUSES)
    v.cents("rate_cents")
    v.integer("budget_minutes", minimum=0)
    v.cents("budget_cents")
    v.date("start_date")
    v.date("deadline")
    v.color("color")
    return v.result()


def _check_client(conn, user_id, client_id):
    row = conn.execute(
        "SELECT id FROM clients WHERE id = ? AND user_id = ?", (client_id, user_id)
    ).fetchone()
    if row is None:
        raise ValidationError("Some fields are invalid.", fields={"client_id": "Client not found."})


def _check_dates(start_date, deadline):
    if start_date and deadline and deadline < start_date:
        raise ValidationError(
            "Some fields are invalid.",
            fields={"deadline": "Deadline cannot be before the start date."},
        )


_SELECT = """
    SELECT p.*,
           c.name AS client_name,
           c.currency AS currency,
           COALESCE(p.rate_cents, c.default_rate_cents) AS effective_rate_cents,
           (SELECT COUNT(*) FROM tasks t
             WHERE t.project_id = p.id AND t.user_id = p.user_id) AS task_count,
           (SELECT COUNT(*) FROM tasks t
             WHERE t.project_id = p.id AND t.user_id = p.user_id AND t.status = 'done') AS done_count,
           (SELECT COALESCE(SUM(t.estimate_minutes), 0) FROM tasks t
             WHERE t.project_id = p.id AND t.user_id = p.user_id) AS estimate_minutes
      FROM projects p
      JOIN clients c ON c.id = p.client_id AND c.user_id = p.user_id
"""


def list_projects(conn, user_id, client_id=None, status=None):
    sql = _SELECT + " WHERE p.user_id = ?"
    params = [user_id]
    if client_id is not None:
        sql += " AND p.client_id = ?"
        params.append(client_id)
    if status is not None:
        if status not in STATUSES:
            raise ValidationError("Some fields are invalid.", fields={"status": "Unknown status."})
        sql += " AND p.status = ?"
        params.append(status)
    sql += " ORDER BY (p.deadline IS NULL), p.deadline, p.name COLLATE NOCASE"
    return [row_to_dict(r) for r in conn.execute(sql, params)]


def get_project(conn, user_id, project_id):
    row = conn.execute(
        _SELECT + " WHERE p.id = ? AND p.user_id = ?", (project_id, user_id)
    ).fetchone()
    if row is None:
        raise NotFound("Project not found.")
    return row_to_dict(row)


def create_project(conn, user_id, data):
    values = _validate(data)
    _check_client(conn, user_id, values["client_id"])
    _check_dates(values.get("start_date"), values.get("deadline"))
    project_id = insert_row(conn, "projects", user_id, values)
    return get_project(conn, user_id, project_id)


def update_project(conn, user_id, project_id, data):
    current = get_project(conn, user_id, project_id)
    values = _validate(data, partial=True)
    if "client_id" in values:
        _check_client(conn, user_id, values["client_id"])
    _check_dates(
        values.get("start_date", current["start_date"]),
        values.get("deadline", current["deadline"]),
    )
    update_row(conn, "projects", project_id, user_id, values)
    return get_project(conn, user_id, project_id)


def delete_project(conn, user_id, project_id):
    get_project(conn, user_id, project_id)
    conn.execute("DELETE FROM projects WHERE id = ? AND user_id = ?", (project_id, user_id))


def dashboard_summary(conn, user_id):
    def scalar(sql):
        return conn.execute(sql, (user_id,)).fetchone()[0]

    return {
        "active_clients": scalar(
            "SELECT COUNT(*) FROM clients WHERE user_id = ? AND archived = 0"
        ),
        "active_projects": scalar(
            "SELECT COUNT(*) FROM projects WHERE user_id = ? AND status = 'active'"
        ),
        "open_tasks": scalar(
            "SELECT COUNT(*) FROM tasks WHERE user_id = ? AND status != 'done'"
        ),
        "upcoming_deadlines": [
            row_to_dict(r)
            for r in conn.execute(
                "SELECT p.id, p.name, p.deadline, p.color, c.name AS client_name"
                "  FROM projects p JOIN clients c ON c.id = p.client_id"
                " WHERE p.user_id = ? AND p.deadline IS NOT NULL"
                "   AND p.status IN ('planned', 'active', 'on_hold')"
                " ORDER BY p.deadline LIMIT 5",
                (user_id,),
            )
        ],
    }
