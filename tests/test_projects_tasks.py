import unittest

from juggle.errors import NotFound, ValidationError
from juggle.services import clients, projects, tasks
from tests.helpers import DbTestCase


class ProjectServiceTests(DbTestCase):
    def setUp(self):
        super().setUp()
        self.client = clients.create_client(
            self.conn, self.user_id, {"name": "Acme", "default_rate_cents": 10000}
        )

    def make(self, **overrides):
        data = {"client_id": self.client["id"], "name": "Website"}
        data.update(overrides)
        return projects.create_project(self.conn, self.user_id, data)

    def test_defaults_and_effective_rate(self):
        project = self.make()
        self.assertEqual(project["status"], "active")
        self.assertIsNone(project["rate_cents"])
        self.assertEqual(project["effective_rate_cents"], 10000)
        self.assertEqual(project["client_name"], "Acme")
        self.assertEqual(self.make(rate_cents=12500)["effective_rate_cents"], 12500)

    def test_deadline_before_start_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            self.make(start_date="2026-12-10", deadline="2026-12-01")
        self.assertIn("deadline", ctx.exception.fields)

    def test_update_checks_dates_against_stored_values(self):
        project = self.make(start_date="2026-12-10")
        with self.assertRaises(ValidationError):
            projects.update_project(self.conn, self.user_id, project["id"], {"deadline": "2026-12-01"})

    def test_invalid_date_and_status(self):
        with self.assertRaises(ValidationError) as ctx:
            self.make(start_date="2026-02-30", status="sleeping")
        self.assertIn("start_date", ctx.exception.fields)
        self.assertIn("status", ctx.exception.fields)

    def test_cannot_use_another_users_client(self):
        foreign = clients.create_client(self.conn, self.other_user_id, {"name": "Not yours"})
        with self.assertRaises(ValidationError) as ctx:
            self.make(client_id=foreign["id"])
        self.assertIn("client_id", ctx.exception.fields)

    def test_filters_and_deadline_ordering(self):
        self.make(name="No deadline")
        self.make(name="Later", deadline="2027-03-01")
        self.make(name="Sooner", deadline="2027-01-01", status="planned")
        names = [p["name"] for p in projects.list_projects(self.conn, self.user_id)]
        self.assertEqual(names, ["Sooner", "Later", "No deadline"])
        planned = projects.list_projects(self.conn, self.user_id, status="planned")
        self.assertEqual([p["name"] for p in planned], ["Sooner"])

    def test_task_counts_and_estimates(self):
        project = self.make()
        tasks.create_task(self.conn, self.user_id, project["id"], {"title": "A", "estimate_minutes": 90})
        tasks.create_task(self.conn, self.user_id, project["id"], {"title": "B", "estimate_minutes": 30, "status": "done"})
        refreshed = projects.get_project(self.conn, self.user_id, project["id"])
        self.assertEqual(refreshed["task_count"], 2)
        self.assertEqual(refreshed["done_count"], 1)
        self.assertEqual(refreshed["estimate_minutes"], 120)

    def test_delete_cascades_tasks(self):
        project = self.make()
        task = tasks.create_task(self.conn, self.user_id, project["id"], {"title": "A"})
        projects.delete_project(self.conn, self.user_id, project["id"])
        with self.assertRaises(NotFound):
            tasks.get_task(self.conn, self.user_id, task["id"])

    def test_dashboard_summary(self):
        project = self.make(deadline="2027-01-15")
        tasks.create_task(self.conn, self.user_id, project["id"], {"title": "Open"})
        summary = projects.dashboard_summary(self.conn, self.user_id)
        self.assertEqual(summary["active_projects"], 1)
        self.assertEqual(summary["open_tasks"], 1)
        self.assertEqual(summary["upcoming_deadlines"][0]["name"], "Website")
        self.assertEqual(projects.dashboard_summary(self.conn, self.other_user_id)["active_projects"], 0)


class TaskServiceTests(DbTestCase):
    def setUp(self):
        super().setUp()
        client = clients.create_client(self.conn, self.user_id, {"name": "Acme"})
        self.project = projects.create_project(
            self.conn, self.user_id, {"client_id": client["id"], "name": "Website"}
        )

    def test_create_assigns_increasing_sort_order(self):
        a = tasks.create_task(self.conn, self.user_id, self.project["id"], {"title": "A"})
        b = tasks.create_task(self.conn, self.user_id, self.project["id"], {"title": "B"})
        self.assertLess(a["sort_order"], b["sort_order"])
        self.assertEqual(a["status"], "todo")
        self.assertEqual(a["priority"], "normal")

    def test_update_and_validation(self):
        task = tasks.create_task(self.conn, self.user_id, self.project["id"], {"title": "A"})
        updated = tasks.update_task(self.conn, self.user_id, task["id"], {"status": "in_progress", "priority": "high"})
        self.assertEqual((updated["status"], updated["priority"]), ("in_progress", "high"))
        with self.assertRaises(ValidationError):
            tasks.update_task(self.conn, self.user_id, task["id"], {"estimate_minutes": -5})
        with self.assertRaises(ValidationError):
            tasks.update_task(self.conn, self.user_id, task["id"], {"title": ""})

    def test_other_user_cannot_touch_tasks(self):
        task = tasks.create_task(self.conn, self.user_id, self.project["id"], {"title": "A"})
        with self.assertRaises(NotFound):
            tasks.list_tasks(self.conn, self.other_user_id, self.project["id"])
        with self.assertRaises(NotFound):
            tasks.create_task(self.conn, self.other_user_id, self.project["id"], {"title": "Sneaky"})
        with self.assertRaises(NotFound):
            tasks.update_task(self.conn, self.other_user_id, task["id"], {"title": "Changed"})
        with self.assertRaises(NotFound):
            tasks.delete_task(self.conn, self.other_user_id, task["id"])


if __name__ == "__main__":
    unittest.main()
