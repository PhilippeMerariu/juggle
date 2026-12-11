CREATE TABLE users (
    id            INTEGER PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT,              -- NULL until login is implemented (M1)
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);

-- Placeholder account used by every request until M1 adds login.
INSERT INTO users (username) VALUES ('local');

CREATE TABLE clients (
    id                   INTEGER PRIMARY KEY,
    user_id              INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name                 TEXT NOT NULL,
    email                TEXT,
    phone                TEXT,
    address              TEXT,
    currency             TEXT NOT NULL DEFAULT 'BRL',
    default_rate_cents   INTEGER NOT NULL DEFAULT 0 CHECK (default_rate_cents >= 0),
    payment_terms_days   INTEGER NOT NULL DEFAULT 30 CHECK (payment_terms_days >= 0),
    notes                TEXT,
    archived             INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1)),
    created_at           TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at           TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX idx_clients_user ON clients(user_id);

CREATE TABLE projects (
    id            INTEGER PRIMARY KEY,
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    client_id     INTEGER NOT NULL REFERENCES clients(id) ON DELETE RESTRICT,
    name          TEXT NOT NULL,
    description   TEXT,
    status        TEXT NOT NULL DEFAULT 'active'
                  CHECK (status IN ('planned', 'active', 'on_hold', 'completed', 'cancelled')),
    rate_cents    INTEGER CHECK (rate_cents IS NULL OR rate_cents >= 0),  -- NULL = use client default
    budget_minutes INTEGER CHECK (budget_minutes IS NULL OR budget_minutes >= 0),
    budget_cents  INTEGER CHECK (budget_cents IS NULL OR budget_cents >= 0),
    start_date    TEXT,
    deadline      TEXT,
    color         TEXT NOT NULL DEFAULT '#4f7cff',
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX idx_projects_user ON projects(user_id);
CREATE INDEX idx_projects_client ON projects(client_id);

CREATE TABLE tasks (
    id                INTEGER PRIMARY KEY,
    user_id           INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    project_id        INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title             TEXT NOT NULL,
    notes             TEXT,
    status            TEXT NOT NULL DEFAULT 'todo'
                      CHECK (status IN ('todo', 'in_progress', 'done')),
    priority          TEXT NOT NULL DEFAULT 'normal'
                      CHECK (priority IN ('low', 'normal', 'high')),
    estimate_minutes  INTEGER CHECK (estimate_minutes IS NULL OR estimate_minutes >= 0),
    sort_order        INTEGER NOT NULL DEFAULT 0,
    created_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now')),
    updated_at        TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
);
CREATE INDEX idx_tasks_user ON tasks(user_id);
CREATE INDEX idx_tasks_project ON tasks(project_id);
