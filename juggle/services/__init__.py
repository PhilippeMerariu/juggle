"""Business logic. Every function takes a sqlite3 connection and the acting user's id."""

import datetime


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def update_row(conn, table, row_id, user_id, values):
    """UPDATE only the given columns (keys come from validated input, never raw user keys)."""
    if not values:
        return
    values = dict(values, updated_at=utc_now())
    assignments = ", ".join("%s = ?" % column for column in values)
    conn.execute(
        "UPDATE %s SET %s WHERE id = ? AND user_id = ?" % (table, assignments),
        list(values.values()) + [row_id, user_id],
    )


def insert_row(conn, table, user_id, values):
    values = dict(values, user_id=user_id)
    columns = ", ".join(values)
    placeholders = ", ".join("?" for _ in values)
    cursor = conn.execute(
        "INSERT INTO %s (%s) VALUES (%s)" % (table, columns, placeholders),
        list(values.values()),
    )
    return cursor.lastrowid
