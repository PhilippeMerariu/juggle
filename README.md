# Juggle

A local project planner for freelancers who run several projects at once: clients,
projects, tasks, time tracking, Gantt planning, invoices and payment follow-up in one place.

This repository is at **milestone M0** (starting codebase). See [PLAN.md](PLAN.md) for the
product plan and [MILESTONES.md](MILESTONES.md) for what comes next.

## Run it

Requires Python 3.8+ and nothing else: no pip installs, no internet, no build step.

```bash
python3 -m juggle                 # starts http://127.0.0.1:8765 and opens the browser
python3 -m juggle --no-browser --port 9000 --db /tmp/juggle-dev.db
```

Data is stored in `~/.local/share/juggle/juggle.db` unless `--db` is given. Migrations run
automatically on start.

## Test it

```bash
python3 -m unittest               # all tests
python3 -m unittest tests.test_clients -v
```

## Project layout

```
juggle/
  __main__.py          CLI entry point (python3 -m juggle)
  server.py            HTTP server: JSON API under /api/, static frontend for everything else
  api.py               Route table: thin handlers that call services
  auth.py              Who is the current user (M0: placeholder 'local' user)
  db.py                SQLite connection + append-only migration runner
  validation.py        Field-by-field input validation
  errors.py            Domain errors -> HTTP status codes
  services/            Business logic (clients, projects, tasks); pure functions over a connection
  migrations/          Numbered .sql files, applied in order, never edited after release
  static/              Frontend: index.html, css/, js/ (plain ES modules, no framework)
tests/                 unittest suite (services + end-to-end API tests)
```

## Conventions (keep these as the project grows)

- **Standard library only.** The target environment has no internet. Don't add dependencies.
- **Every user-owned row has `user_id`, and every query filters on it.** Any id that comes
  from a request (e.g. `client_id`) must be checked to belong to the same user before use.
- **Money is integer cents.** Never store or calculate money with floats.
- **Durations are integer minutes.** Dates are `YYYY-MM-DD`; timestamps are UTC ISO strings.
- **Business logic lives in `services/` and has tests.** The frontend displays data and
  collects input; it doesn't own rules like totals, scheduling or invoice math.
- **Schema changes are new migration files** (`0002_something.sql`), never edits to old ones.
- **Frontend rendering goes through the `html` tagged template** in `static/js/util.js`,
  which escapes every interpolated value.

## API (M0)

| Method | Path | Notes |
|---|---|---|
| GET | `/api/health` | Server status and version |
| GET | `/api/me` | Current user |
| GET | `/api/dashboard` | Counts and upcoming deadlines |
| GET, POST | `/api/clients` | `?archived=1` includes archived clients |
| GET, PUT, DELETE | `/api/clients/{id}` | DELETE returns 409 if the client has projects |
| GET, POST | `/api/projects` | Filters: `?client_id=`, `?status=` |
| GET, PUT, DELETE | `/api/projects/{id}` | DELETE removes the project's tasks |
| GET, POST | `/api/projects/{id}/tasks` | |
| PUT, DELETE | `/api/tasks/{id}` | |

Errors look like `{"error": {"code": "validation_error", "message": "...", "fields": {"name": "..."}}}`.
