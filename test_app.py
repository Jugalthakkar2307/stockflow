import shutil
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

import analytics, auth, csv_tools, extras
import app as main

SITE = {"Origin": "http://localhost"}

REAL_DB = main.DB

class StockFlowTests(unittest.TestCase):
    def setUp(self):
        # work on a copy, so your real data stays safe
        self.folder = tempfile.TemporaryDirectory()
        self.db = Path(self.folder.name) / "test.db"
        shutil.copy(REAL_DB, self.db)
        for module in (main, analytics, auth, csv_tools, extras):
            module.DB = self.db
        self.run_sql("DELETE FROM users")
        self.client = main.app.test_client()

    def tearDown(self):
        self.folder.cleanup()

    def run_sql(self, sql):
        with closing(sqlite3.connect(self.db)) as db, db:
            return db.execute(sql).fetchone()

    def post(self, url, data, headers=SITE):
        return self.client.post(url, data=data, headers=headers)

    def sign_up(self, password="Test@1234"):
        return self.post("/login", {"username": "tester", "password": password, "confirm": password})

    def test_login_required(self):
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_weak_password_rejected(self):
        self.assertIn(b"Password needs", self.sign_up("abc").data)

    def test_pages_open_after_login(self):
        self.sign_up()
        for url in ("/", "/products", "/analytics", "/data"):
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_stock_cannot_go_negative(self):
        self.sign_up()
        pid = self.run_sql("SELECT id FROM products")[0]
        response = self.post(f"/products/{pid}/stock", {"qty": "99999", "direction": "out"})
        self.assertIn("error=1", response.location)

    def test_other_website_blocked(self):
        response = self.post("/logout", {}, {"Origin": "http://bad.example"})
        self.assertEqual(response.status_code, 403)

if __name__ == "__main__":
    unittest.main()