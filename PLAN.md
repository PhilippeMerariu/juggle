# Juggle: product plan

## Concept

A desktop project planner for freelancers juggling several projects at once. It keeps
clients, projects, tasks, tracked time and invoices in one place, and gives a single view
across all projects that answers: *what should I work on today, am I overbooked, what can I
bill, and who owes me money?*

Several people can use the same installation. Each person has their own account, and
their data is private to that account.

## Architecture

- **Backend:** Python 3 standard library only (`http.server`, `sqlite3`, `hashlib`,
  `secrets`). A local JSON API plus an append-only migration system.
- **Frontend:** plain JavaScript modules, HTML and CSS served by the backend. No framework,
  no build step. Charts (Gantt, workload, reports) are drawn in SVG by hand.
- **Desktop app:** `python3 -m juggle` starts the server and opens the browser. Data lives
  in `~/.local/share/juggle/juggle.db`.
- **Tests:** `python3 -m unittest`. Business logic is in Python services so it can be
  tested without a browser.
- **Offline:** no internet, no package installs, no external services.

## Accounts and data ownership

Simple username + password login:

- Passwords are hashed with `hashlib.pbkdf2_hmac` (SHA-256, random per-user salt, high
  iteration count) and compared with `hmac.compare_digest`. Plain passwords are never stored.
- A successful login creates a random session token (`secrets`), kept in an HttpOnly cookie.
  Sessions expire, and logout deletes them.
- Every user-owned table has `user_id`. Every query filters by the logged-in user, and any
  id from a request is checked to belong to that user. User A can never read, change or
  reference user B's records.
- **Deliberately out of scope:** password reset, email verification, roles/admins,
  two-factor auth, OAuth, rate limiting. Login exists to separate users' data, not as a
  security feature in its own right.

## Data model

| Entity | Key fields |
|---|---|
| User | username, password hash, created |
| Session | user, token hash, expires |
| Client | name, contact details, currency, default hourly rate, payment terms (days), archived |
| Project | client, rate (or client default), budget (hours/money), start, deadline, status, color |
| Task | project, parent task (subtasks), estimate, start date, duration, status, priority, dependencies |
| Time entry | task, start, end, note, billable, invoice it was billed on |
| Invoice | client, number, issue/sent/due dates, currency, tax, status; lines are frozen copies of billed time |
| Payment | invoice, amount, date received, note |
| Settings | business details, weekly capacity, working days, holidays, invoice number format |

## Features

- **Clients and projects:** create, edit, archive; project progress from task estimates.
- **Tasks:** subtasks, priorities, statuses, estimates, dependencies.
- **Time tracking:** one running timer that survives a restart, manual entries, edit/split,
  weekly timesheet, overlap warnings, rounding rules.
- **Planning:** Gantt per project and a portfolio Gantt across all projects; dependencies
  reschedule automatically on working days; critical path and slack highlighted.
- **Prioritization:** weekly workload against capacity (overbooked weeks flagged) and a
  Today list ranked by deadline, priority and slack across all projects.
- **Invoicing:** invoices from unbilled time, numbering, tax, multiple currencies (manual
  exchange rates), printable invoice saved as PDF from the browser; billed time is locked.
- **Payments and follow-up:** no bank connections. Users record payments received
  (including partial payments). The app tracks sent, paid-on-time, late and overdue invoices,
  warns about overdue and soon-due invoices, shows each client's payment track record, and
  drafts a reminder message to copy into an email.
- **Reports:** revenue by client and month, estimated vs actual hours, budget burn, CSV
  export, backup and restore.

## Out of scope

Bank integrations, online payments, sending email, cloud sync, mobile app, team
collaboration on shared projects.
