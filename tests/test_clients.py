import unittest

from juggle.errors import Conflict, NotFound, ValidationError
from juggle.services import clients, projects
from tests.helpers import DbTestCase


class ClientServiceTests(DbTestCase):
    def make(self, user_id=None, **overrides):
        data = {"name": "Acme Ltda", "currency": "BRL", "default_rate_cents": 15000}
        data.update(overrides)
        return clients.create_client(self.conn, user_id or self.user_id, data)

    def test_create_and_get(self):
        client = self.make(email="ops@acme.example")
        self.assertEqual(client["name"], "Acme Ltda")
        self.assertEqual(client["default_rate_cents"], 15000)
        self.assertEqual(client["payment_terms_days"], 30)
        self.assertFalse(client["archived"])
        self.assertEqual(clients.get_client(self.conn, self.user_id, client["id"]), client)

    def test_name_required(self):
        with self.assertRaises(ValidationError) as ctx:
            clients.create_client(self.conn, self.user_id, {"name": "   "})
        self.assertIn("name", ctx.exception.fields)

    def test_rejects_float_money_and_bad_email(self):
        with self.assertRaises(ValidationError) as ctx:
            self.make(default_rate_cents=150.5, email="not-an-email")
        self.assertIn("default_rate_cents", ctx.exception.fields)
        self.assertIn("email", ctx.exception.fields)

    def test_currency_is_normalised(self):
        self.assertEqual(self.make(currency="usd")["currency"], "USD")

    def test_partial_update(self):
        client = self.make()
        updated = clients.update_client(self.conn, self.user_id, client["id"], {"payment_terms_days": 15})
        self.assertEqual(updated["payment_terms_days"], 15)
        self.assertEqual(updated["name"], "Acme Ltda")

    def test_archive_hides_from_default_list(self):
        client = self.make()
        clients.update_client(self.conn, self.user_id, client["id"], {"archived": True})
        self.assertEqual(clients.list_clients(self.conn, self.user_id), [])
        self.assertEqual(len(clients.list_clients(self.conn, self.user_id, include_archived=True)), 1)

    def test_list_sorted_by_name(self):
        self.make(name="beta")
        self.make(name="Alpha")
        names = [c["name"] for c in clients.list_clients(self.conn, self.user_id)]
        self.assertEqual(names, ["Alpha", "beta"])

    def test_delete_blocked_when_projects_exist(self):
        client = self.make()
        projects.create_project(self.conn, self.user_id, {"client_id": client["id"], "name": "Site"})
        with self.assertRaises(Conflict):
            clients.delete_client(self.conn, self.user_id, client["id"])

    def test_delete(self):
        client = self.make()
        clients.delete_client(self.conn, self.user_id, client["id"])
        with self.assertRaises(NotFound):
            clients.get_client(self.conn, self.user_id, client["id"])

    def test_users_cannot_see_each_others_clients(self):
        mine = self.make(name="Mine")
        theirs = self.make(user_id=self.other_user_id, name="Theirs")
        self.assertEqual([c["name"] for c in clients.list_clients(self.conn, self.user_id)], ["Mine"])
        with self.assertRaises(NotFound):
            clients.get_client(self.conn, self.user_id, theirs["id"])
        with self.assertRaises(NotFound):
            clients.update_client(self.conn, self.user_id, theirs["id"], {"name": "Hijacked"})
        with self.assertRaises(NotFound):
            clients.delete_client(self.conn, self.other_user_id, mine["id"])


if __name__ == "__main__":
    unittest.main()
