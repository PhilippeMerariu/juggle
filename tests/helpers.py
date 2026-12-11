"""Shared test fixtures."""

import os
import tempfile
import unittest

from juggle import db


class DbTestCase(unittest.TestCase):
    """Gives each test a fresh migrated database file, the seeded user and a second user."""

    def setUp(self):
        handle, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(handle)
        self.conn = db.connect(self.db_path)
        db.migrate(self.conn)
        self.user_id = self.conn.execute(
            "SELECT id FROM users WHERE username = 'local'"
        ).fetchone()["id"]
        self.other_user_id = self.conn.execute(
            "INSERT INTO users (username) VALUES ('someone_else')"
        ).lastrowid
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        for suffix in ("", "-wal", "-shm", "-journal"):
            try:
                os.remove(self.db_path + suffix)
            except FileNotFoundError:
                pass
