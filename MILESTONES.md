# Milestones

Every milestone must keep `python3 -m unittest` passing, add tests for its own logic, and
follow the conventions in README.md (standard library only, `user_id` on every query,
money in cents, business logic in `services/`).

---

## M0: Starting codebase ✅

Server, migrations, clients/projects/tasks with full create/edit/delete, dashboard,
app shell, test suite. All data already stored per user via a placeholder `local` user.

---

## M1: Accounts and login

**Scope**
- Register (username + password, minimum 8 characters), log in, log out.
- Password hashing with `hashlib.pbkdf2_hmac` (SHA-256, 16+ byte random salt, high
  iteration count), stored as one string including algorithm, iterations, salt and hash.
  Compared with `hmac.compare_digest`.
- Sessions table: random token from `secrets`, stored hashed, with an expiry (e.g. 14 days).
  Cookie is HttpOnly, SameSite=Strict, Path=/. Logout deletes the session.
- `auth.current_user_id()` reads the session. Every `/api/` route except health, register and
  login returns 401 without a valid session.
- Frontend: login and register screens; any 401 sends the user to login; the sidebar shows
  the username and a logout button.
- Existing data: the first account registered takes over the records of the placeholder
  `local` user. The placeholder can't be logged into.
- Out of scope: password reset, email, roles, 2FA, rate limiting.

**Done when**
- `python3 -m unittest` passes, including new tests that over HTTP:
  register two users, create data as user A, and show that user B gets 404 when reading,
  updating or deleting it, and that B can't create a project with A's client id.
- Without a cookie, `/api/clients` returns 401.
- The database contains no plain-text passwords.
- In the browser: register, log out, log back in, and the data is still there; a second
  account sees an empty app.

---

## M2: Tasks and subtasks

**Scope:** nested subtasks (`parent_id`, via a new migration), reordering, progress rolling
up from subtasks to parents to the project, deleting a parent (decide: cascade or block).

**Done when** a project with nested tasks shows correct progress at every level, tests cover
the roll-up math and parent deletion, and a parent can't be made its own descendant.

---

## M3: Time tracking

**Scope:** one running timer per user that survives closing the app; start/stop from any
task; manual entries; edit and split entries; weekly timesheet; overlap detection; rounding
rules (e.g. to 6 or 15 minutes) in settings.

**Done when** a timer started, then the app restarted, then stopped, records the right
duration; timesheet totals match entries; tests cover overlaps, entries crossing midnight,
rounding and time zones (stored in UTC, shown in local time).

---

## M4: Project Gantt chart

**Scope:** tasks get a start date and duration in working days; SVG Gantt per project;
finish-to-start dependencies; moving a task reschedules its dependents; weekends and
holidays skipped; dependency cycles rejected; drag to move/resize bars.

**Done when** moving a task pushes its dependents forward past weekends/holidays, creating a
cycle is rejected with a clear error, and the scheduling logic has its own tests.

---

## M5: Portfolio view and prioritization

**Scope:** all projects on one timeline; critical path and slack; weekly workload chart
(planned hours vs capacity, overbooked weeks in red); a Today list ranked by deadline,
priority and slack across projects.

**Done when** an overbooked week is flagged, critical tasks are highlighted, and the Today
ordering can be verified by hand from the documented ranking rule.

---

## M6: Invoicing

**Scope:** create an invoice for a client from unbilled billable time; sequential numbering
per user; tax; currency per client with manually entered exchange rates; printable invoice
page (save as PDF from the browser); statuses draft → sent; billed entries locked.

**Done when** invoice totals equal the sum of their lines in cents, the same time can't be
billed twice, deleting a draft frees its time entries, numbering has no duplicates, and the
print preview fits one page for a typical invoice.

---

## M7: Payments and follow-up

**Scope**
- Marking an invoice sent sets the sent date and the due date (client's payment terms).
- Record payments received: amount, date, note; partial payments; balance due.
- Status is calculated: sent, partly paid, paid, paid late, overdue.
- Warnings: dashboard banner and count of overdue invoices; invoices due in the next 3 days;
  aging groups (1–15, 16–30, 31–60, 60+ days overdue).
- Client track record: percentage paid on time, average days late.
- Reminder text for an overdue invoice (client, number, amount due, days overdue), ready to
  copy. Nothing is sent by the app.

**Done when** tests cover: payment on the due date counts as on time; partial payment past
due is still overdue; overpayment is rejected or clearly handled; overdue is computed from
today's date, not stored; and the dashboard warning matches the overdue list.

---

## M8: Reports, export and polish

**Scope:** revenue by client and month, estimated vs actual hours, budget burn, charts;
CSV export; backup and restore of a user's data; search; keyboard shortcuts; empty/error
states; sample data for new accounts.

**Done when** report numbers match hand calculations, a backup restored into a fresh database
reproduces the same data, and the app has no console errors in normal use.
