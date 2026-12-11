from ..db import row_to_dict
from ..errors import Conflict, NotFound
from ..validation import Validator
from . import insert_row, update_row


def _validate(data, partial=False):
    v = Validator(data, partial=partial)
    v.text("name", required=True, max_len=120)
    v.email("email")
    v.text("phone", max_len=40)
    v.text("address", max_len=500)
    v.currency("currency")
    v.cents("default_rate_cents", nullable=False)
    v.integer("payment_terms_days", minimum=0, maximum=365, nullable=False)
    v.text("notes", max_len=5000)
    v.boolean("archived")
    clean = v.result()
    if "archived" in clean:
        clean["archived"] = int(clean["archived"])
    return clean


def _serialize(row):
    client = row_to_dict(row)
    client["archived"] = bool(client["archived"])
    return client


_SELECT = """
    SELECT c.*,
           (SELECT COUNT(*) FROM projects p
             WHERE p.client_id = c.id AND p.user_id = c.user_id) AS project_count
      FROM clients c
"""


def list_clients(conn, user_id, include_archived=False):
    sql = _SELECT + " WHERE c.user_id = ?"
    if not include_archived:
        sql += " AND c.archived = 0"
    sql += " ORDER BY c.name COLLATE NOCASE"
    return [_serialize(r) for r in conn.execute(sql, (user_id,))]


def get_client(conn, user_id, client_id):
    row = conn.execute(
        _SELECT + " WHERE c.id = ? AND c.user_id = ?", (client_id, user_id)
    ).fetchone()
    if row is None:
        raise NotFound("Client not found.")
    return _serialize(row)


def create_client(conn, user_id, data):
    values = _validate(data)
    client_id = insert_row(conn, "clients", user_id, values)
    return get_client(conn, user_id, client_id)


def update_client(conn, user_id, client_id, data):
    get_client(conn, user_id, client_id)  # 404 if missing or not owned
    values = _validate(data, partial=True)
    update_row(conn, "clients", client_id, user_id, values)
    return get_client(conn, user_id, client_id)


def delete_client(conn, user_id, client_id):
    client = get_client(conn, user_id, client_id)
    if client["project_count"]:
        raise Conflict(
            "This client has projects. Archive the client instead, "
            "or delete its projects first."
        )
    conn.execute("DELETE FROM clients WHERE id = ? AND user_id = ?", (client_id, user_id))
