"""JSON API routes. Handlers are thin: parse the request, call a service, return data."""

import re

from . import __version__, auth
from .errors import ValidationError
from .services import clients, projects, tasks

ROUTES = []


def route(method, pattern):
    regex = re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>[0-9]+)", pattern) + "$")

    def decorator(func):
        ROUTES.append((method, regex, func))
        return func

    return decorator


def match(method, path):
    """Return (handler, params) on a match.

    Otherwise return (None, path_matched): path_matched is True when the path exists
    but not for this method, so the server can answer 405 instead of 404.
    """
    path_matched = False
    for route_method, regex, func in ROUTES:
        m = regex.match(path)
        if m:
            path_matched = True
            if route_method == method:
                return func, {k: int(v) for k, v in m.groupdict().items()}
    return None, path_matched


def _query_int(request, key):
    values = request.query.get(key)
    if not values:
        return None
    try:
        return int(values[0])
    except ValueError:
        raise ValidationError("Some fields are invalid.", fields={key: "Must be a whole number."})


def _query_flag(request, key):
    values = request.query.get(key)
    return bool(values) and values[0] in ("1", "true", "yes")


@route("GET", "/api/health")
def health(request):
    return 200, {"status": "ok", "version": __version__}


@route("GET", "/api/me")
def me(request):
    return 200, auth.current_user(request)


@route("GET", "/api/dashboard")
def dashboard(request):
    return 200, projects.dashboard_summary(request.conn, request.user_id)


@route("GET", "/api/clients")
def list_clients(request):
    data = clients.list_clients(
        request.conn, request.user_id, include_archived=_query_flag(request, "archived")
    )
    return 200, data


@route("POST", "/api/clients")
def create_client(request):
    return 201, clients.create_client(request.conn, request.user_id, request.body)


@route("GET", "/api/clients/{id}")
def get_client(request):
    return 200, clients.get_client(request.conn, request.user_id, request.params["id"])


@route("PUT", "/api/clients/{id}")
def update_client(request):
    return 200, clients.update_client(
        request.conn, request.user_id, request.params["id"], request.body
    )


@route("DELETE", "/api/clients/{id}")
def delete_client(request):
    clients.delete_client(request.conn, request.user_id, request.params["id"])
    return 204, None


@route("GET", "/api/projects")
def list_projects(request):
    status = request.query.get("status", [None])[0]
    data = projects.list_projects(
        request.conn,
        request.user_id,
        client_id=_query_int(request, "client_id"),
        status=status,
    )
    return 200, data


@route("POST", "/api/projects")
def create_project(request):
    return 201, projects.create_project(request.conn, request.user_id, request.body)


@route("GET", "/api/projects/{id}")
def get_project(request):
    return 200, projects.get_project(request.conn, request.user_id, request.params["id"])


@route("PUT", "/api/projects/{id}")
def update_project(request):
    return 200, projects.update_project(
        request.conn, request.user_id, request.params["id"], request.body
    )


@route("DELETE", "/api/projects/{id}")
def delete_project(request):
    projects.delete_project(request.conn, request.user_id, request.params["id"])
    return 204, None


@route("GET", "/api/projects/{id}/tasks")
def list_tasks(request):
    return 200, tasks.list_tasks(request.conn, request.user_id, request.params["id"])


@route("POST", "/api/projects/{id}/tasks")
def create_task(request):
    return 201, tasks.create_task(
        request.conn, request.user_id, request.params["id"], request.body
    )


@route("PUT", "/api/tasks/{id}")
def update_task(request):
    return 200, tasks.update_task(
        request.conn, request.user_id, request.params["id"], request.body
    )


@route("DELETE", "/api/tasks/{id}")
def delete_task(request):
    tasks.delete_task(request.conn, request.user_id, request.params["id"])
    return 204, None
