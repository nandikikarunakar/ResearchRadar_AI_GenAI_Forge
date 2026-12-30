"""Functional tests with a disposable SQLite or PostgreSQL database."""

import os
import secrets
import unittest
from pathlib import Path
from unittest.mock import patch

import security
import settings
from database import migrate
from fastapi.testclient import TestClient
from main import app
from services.arxiv import parse
from services.gemini import Answer

HEAD = {"X-ResearchRadar": "1"}


def credentials():
    return {
        "username": "user_" + secrets.token_hex(7),
        "password": secrets.token_urlsafe(22),
    }


def client():
    return TestClient(app, headers=HEAD, base_url="https://testserver")


class AccountTests(unittest.TestCase):
    def setUp(self):
        migrate()
        security.windows.clear()
        self.a = client()
        self.b = client()
        self.paper = parse(Path(__file__).with_name("paper.xml").read_bytes())[0][
            0
        ].model_dump(mode="json")
        self.creds = credentials()

    def register(self, c, data):
        r = c.post("/api/auth/register", json=data)
        self.assertEqual(r.status_code, 201, r.text)
        self.assertIn("HttpOnly", r.headers["set-cookie"])
        return r.json()["recovery"]

    def test_isolation_and_conflicting_edits(self):
        self.assertEqual(self.a.get("/api/library").status_code, 401)
        self.register(self.a, self.creds)
        self.register(self.b, credentials())
        for _ in range(2):
            self.assertEqual(
                self.a.post("/api/library/save", json=self.paper).status_code, 200
            )
        self.assertEqual(len(self.a.get("/api/library").json()["items"]), 1)
        edit = {"id": self.paper["id"], "note": "My private note", "revision": 1}
        self.assertEqual(self.b.post("/api/library/note", json=edit).status_code, 409)
        self.assertEqual(self.b.get("/api/library").json()["items"], [])
        self.assertEqual(self.a.post("/api/library/note", json=edit).status_code, 200)
        self.assertEqual(self.a.post("/api/library/note", json=edit).status_code, 409)
        self.assertEqual(
            self.a.get("/api/library").json()["items"][0]["note"], edit["note"]
        )
        key = {"id": self.paper["id"], "revision": 2}
        self.assertEqual(self.b.post("/api/library/remove", json=key).status_code, 409)
        self.assertEqual(self.a.post("/api/library/remove", json=key).status_code, 200)
        self.assertEqual(self.a.get("/api/library").json()["items"], [])

    def test_recovery_revokes_all_devices_and_rotates(self):
        old = self.register(self.a, self.creds)
        self.assertEqual(
            self.b.post("/api/auth/login", json=self.creds).status_code, 200
        )
        reset = {**self.creds, "password": secrets.token_urlsafe(24), "recovery": old}
        result = self.a.post("/api/auth/recover", json=reset)
        self.assertNotEqual(result.json()["recovery"], old)
        self.assertEqual(self.b.get("/api/library").status_code, 401)
        self.assertEqual(self.b.post("/api/auth/recover", json=reset).status_code, 400)
        self.assertEqual(self.a.post("/api/auth/logout", json={}).status_code, 200)
        self.assertIsNone(self.a.get("/api/auth/me").json()["user"])
        self.assertEqual(
            self.a.post("/api/auth/login", json=self.creds).status_code, 401
        )
        reset.pop("recovery")
        self.assertEqual(self.a.post("/api/auth/login", json=reset).status_code, 200)

    def test_validation_headers_and_links(self):
        bad = {**self.creds, "username": "?"}
        r = self.a.post("/api/auth/register", json=bad)
        self.assertEqual(r.status_code, 422)
        self.assertNotIn(bad["password"], r.text)
        self.assertEqual(
            TestClient(app).post("/api/auth/register", json=self.creds).status_code, 403
        )
        self.register(self.a, self.creds)
        paper = {**self.paper, "url": "https://example.org/"}
        self.assertEqual(self.a.post("/api/library/save", json=paper).status_code, 422)
        self.assertEqual(
            self.a.get("/api/library").headers["cache-control"], "no-store"
        )
        self.assertEqual(self.a.get("/api/ready").status_code, 200)

    def test_invite_and_hosted_ai_budget(self):
        invite = secrets.token_urlsafe(24)
        payload = {
            "title": self.paper["title"],
            "abstract": self.paper["abstract"],
            "question": "Explain",
        }
        with (
            patch.multiple(settings, HOSTED=True, CODE=invite, DAILY=1),
            patch.dict(os.environ, {"GEMINI_API_KEY": "offline"}),
            patch("routes.ai.generate", return_value=Answer(answer="fixture")) as gen,
        ):
            self.assertEqual(self.a.post("/api/ai/chat", json=payload).status_code, 401)
            self.assertEqual(
                self.a.post("/api/auth/register", json=self.creds).status_code, 403
            )
            self.register(self.a, {**self.creds, "invite": invite})
            self.assertEqual(self.a.post("/api/ai/chat", json=payload).status_code, 200)
            self.assertEqual(self.a.post("/api/ai/chat", json=payload).status_code, 429)
            self.assertEqual(gen.call_count, 1)
        security.windows.clear()

    def test_short_term_throttling(self):
        for _ in range(12):
            self.a.post("/api/auth/login", json={})
        self.assertEqual(self.a.post("/api/auth/login", json={}).status_code, 429)
        security.windows.clear()
