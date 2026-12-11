"""End-to-end tests against a real server on a random port."""

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from juggle.server import create_server


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handle, cls.db_path = tempfile.mkstemp(suffix=".db")
        os.close(handle)
        cls.server = create_server(cls.db_path, port=0)
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        os.remove(cls.db_path)

    def call(self, method, path, body=None, content_type="application/json", raw=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        req = urllib.request.Request(self.base + path, data=data, method=method)
        if data is not None:
            req.add_header("Content-Type", content_type)
        try:
            with urllib.request.urlopen(req) as resp:
                text = resp.read().decode()
                return resp.status, (json.loads(text) if text and "json" in resp.headers.get("Content-Type", "") else text)
        except urllib.error.HTTPError as err:
            text = err.read().decode()
            try:
                return err.code, json.loads(text)
            except ValueError:
                return err.code, text

    def test_health(self):
        status, body = self.call("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "ok")

    def test_me_returns_placeholder_user(self):
        status, body = self.call("GET", "/api/me")
        self.assertEqual((status, body["username"]), (200, "local"))

    def test_client_project_task_flow(self):
        status, client = self.call("POST", "/api/clients", {"name": "Flow Co", "default_rate_cents": 9000})
        self.assertEqual(status, 201)
        status, project = self.call("POST", "/api/projects", {"client_id": client["id"], "name": "App"})
        self.assertEqual(status, 201)
        status, task = self.call("POST", "/api/projects/%d/tasks" % project["id"], {"title": "Design", "estimate_minutes": 60})
        self.assertEqual(status, 201)
        status, listed = self.call("GET", "/api/projects/%d/tasks" % project["id"])
        self.assertEqual([t["id"] for t in listed], [task["id"]])
        status, updated = self.call("PUT", "/api/tasks/%d" % task["id"], {"status": "done"})
        self.assertEqual(updated["status"], "done")
        status, _ = self.call("DELETE", "/api/projects/%d" % project["id"])
        self.assertEqual(status, 204)
        status, _ = self.call("DELETE", "/api/clients/%d" % client["id"])
        self.assertEqual(status, 204)

    def test_validation_errors_are_reported_per_field(self):
        status, body = self.call("POST", "/api/clients", {"name": "", "default_rate_cents": "lots"})
        self.assertEqual(status, 400)
        self.assertEqual(body["error"]["code"], "validation_error")
        self.assertIn("name", body["error"]["fields"])
        self.assertIn("default_rate_cents", body["error"]["fields"])

    def test_not_found_and_method_not_allowed(self):
        self.assertEqual(self.call("GET", "/api/clients/999999")[0], 404)
        self.assertEqual(self.call("GET", "/api/nope")[0], 404)
        self.assertEqual(self.call("DELETE", "/api/clients")[0], 405)

    def test_requires_json_content_type(self):
        status, body = self.call("POST", "/api/clients", raw=b"name=x", content_type="application/x-www-form-urlencoded")
        self.assertEqual(status, 415)

    def test_invalid_json(self):
        status, body = self.call("POST", "/api/clients", raw=b"{not json")
        self.assertEqual(status, 400)

    def test_serves_frontend_and_blocks_path_traversal(self):
        status, body = self.call("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("<title>Juggle</title>", body)
        status, body = self.call("GET", "/js/app.js")
        self.assertEqual(status, 200)
        status, body = self.call("GET", "/../../../../etc/passwd")
        self.assertNotIn("root:", body)
        status, body = self.call("GET", "/%2e%2e/%2e%2e/juggle/db.py")
        self.assertNotIn("import sqlite3", body)


if __name__ == "__main__":
    unittest.main()
