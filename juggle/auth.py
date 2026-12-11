LOCAL_USERNAME = "local"


def current_user_id(request):
    row = request.conn.execute(
        "SELECT id FROM users WHERE username = ?", (LOCAL_USERNAME,)
    ).fetchone()
    if row is None:
        raise RuntimeError("Seeded 'local' user is missing; run migrations.")
    return row["id"]


def current_user(request):
    row = request.conn.execute(
        "SELECT id, username, created_at FROM users WHERE id = ?",
        (current_user_id(request),),
    ).fetchone()
    return dict(row)
