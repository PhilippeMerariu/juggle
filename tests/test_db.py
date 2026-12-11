import tempfile
import unittest
from pathlib import Path

from juggle import db
from tests.helpers import DbTestCase


class MigrationTests(DbTestCase):
    def test_tables_exist(self):
        names = {
            r["name"]
            for r in self.conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        }
        for table in ("users", "clients", "projects", "tasks", "schema_migrations"):
            self.assertIn(table, names)

    def test_migrate_is_idempotent(self):
        self.assertEqual(db.migrate(self.conn), [])

    def test_local_user_is_seeded(self):
        self.assertIsNotNone(self.user_id)

    def test_foreign_keys_enforced(self):
        with self.assertRaises(Exception):
            self.conn.execute(
                "INSERT INTO projects (user_id, client_id, name) VALUES (?, 9999, 'x')",
                (self.user_id,),
            )

    def test_every_user_table_has_user_id(self):
        for table in ("clients", "projects", "tasks"):
            columns = {r["name"] for r in self.conn.execute("PRAGMA table_info(%s)" % table)}
            self.assertIn("user_id", columns, table)


class MigrationRunnerTests(unittest.TestCase):
    def test_failed_migration_is_rolled_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "0001_ok.sql").write_text("CREATE TABLE a (id INTEGER);")
            Path(tmp, "0002_bad.sql").write_text("CREATE TABLE b (id INTEGER); NOT VALID SQL;")
            conn = db.connect(":memory:")
            with self.assertRaises(Exception):
                db.migrate(conn, tmp)
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            self.assertIn("a", tables)
            self.assertNotIn("b", tables)
            self.assertEqual(db.applied_migrations(conn), {"0001_ok"})

    def test_rejects_badly_named_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "oops.sql").write_text("SELECT 1;")
            with self.assertRaises(ValueError):
                db.migrate(db.connect(":memory:"), tmp)


if __name__ == "__main__":
    unittest.main()
