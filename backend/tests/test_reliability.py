"""Run via check.py on disposable data. No real Gemini client or API key needed."""

import os
import secrets
import time
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import httpx
import security
import settings
from argon2 import PasswordHasher
from database import engine, migrate
from fastapi.testclient import TestClient
from google.genai.errors import APIError
from main import app
from services.arxiv import parse
from services.gemini import Answer
from sqlalchemy import text
from sqlalchemy.exc import OperationalError


class Reliability(unittest.TestCase):
    def setUp(self):
        migrate()
        security.windows.clear()
        self.c = TestClient(
            app, base_url="https://testserver", headers={"X-ResearchRadar": "1"}
        )
        self.creds = {
            "username": "test_" + secrets.token_hex(6),
            "password": secrets.token_urlsafe(20),
        }
        self.paper = parse(Path(__file__).with_name("paper.xml").read_bytes())[0][
            0
        ].model_dump(mode="json")
        self.question = {
            "title": self.paper["title"],
            "abstract": self.paper["abstract"],
            "question": "Explain it.",
        }

    def tearDown(self):
        security.windows.clear()

    def test_registration_duplicate_expiry_and_hashing(self):
        res = self.c.post("/api/auth/register", json=self.creds)
        self.assertEqual(res.status_code, 201)
        self.assertEqual(
            self.c.post("/api/auth/register", json=self.creds).status_code, 409
        )
        with engine.begin() as db:
            row = db.execute(
                text(
                    "SELECT id,passhash,recovery from accounts WHERE username=:username"
                ),
                self.creds,
            ).one()
            self.assertTrue(row.passhash.startswith("$argon2id$"))
            self.assertTrue(
                PasswordHasher().verify(row.passhash, self.creds["password"])
            )
            self.assertNotEqual(row.recovery, res.json()["recovery"])
            db.execute(
                text("UPDATE sessions SET expires=0 WHERE owner=:id"), {"id": row.id}
            )
        self.assertEqual(self.c.get("/api/library").status_code, 401)
        self.assertIsNone(self.c.get("/api/auth/me").json()["user"])

    def test_copy_repeat_preserves_notes(self):
        self.c.post("/api/auth/register", json=self.creds)
        body = {"items": [self.paper, self.paper]}
        self.assertEqual(self.c.post("/api/library/copy", json=body).status_code, 200)
        self.c.post(
            "/api/library/note",
            json={"id": self.paper["id"], "revision": 1, "note": "test"},
        )
        self.c.post("/api/library/copy", json=body)
        items = self.c.get("/api/library").json()["items"]
        self.assertEqual([p["note"] for p in items], ["test"])

    def test_outage_and_recovery(self):
        with patch.object(
            engine,
            "connect",
            side_effect=OperationalError("private", {}, Exception("test")),
        ):
            r = self.c.get("/api/ready")
            self.assertEqual(r.status_code, 503)
            self.assertNotIn("private", r.text)
        self.assertEqual(self.c.get("/api/ready").status_code, 200)

    def test_budget_does_not_charge_invalid_body(self):
        self.c.post("/api/auth/register", json=self.creds)
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-only"}),
            patch("routes.ai.generate", return_value=Answer(answer="test")),
        ):
            self.assertEqual(self.c.post("/api/ai/chat", json={}).status_code, 422)
            self.assertEqual(self.c.get("/api/auth/me").json()["used"], 0)
            self.assertEqual(
                self.c.post("/api/ai/chat", json=self.question).status_code, 200
            )
            self.assertEqual(self.c.get("/api/auth/me").json()["used"], 1)

    def test_hosted_cookie_headers(self):
        with patch.multiple(settings, HOSTED=True, COOKIE="__Host-rr"):
            r = self.c.post("/api/auth/register", json=self.creds)
            for key in ["Secure", "HttpOnly", "SameSite=lax", "Path=/", "__Host-rr"]:
                self.assertIn(key, r.headers["set-cookie"])
            self.assertIn(
                "frame-ancestors 'none'", r.headers["content-security-policy"]
            )
            self.assertEqual(self.c.get("/api/library").status_code, 200)

    def test_auth_and_input_validation(self):
        for payload in [
            {"username": "bad!", "password": "abc"},
            {"username": "valid_user", "password": "short"},
        ]:
            self.assertEqual(
                self.c.post("/api/auth/register", json=payload).status_code, 422
            )
        self.assertEqual(
            self.c.get("/api/research/search", params={"q": "a" * 151}).status_code, 422
        )
        self.assertEqual(
            self.c.get("/api/research/search", params={"q": "word " * 20}).status_code,
            422,
        )
        self.assertEqual(
            self.c.get("/api/research/search", params={"q": "!!?"}).status_code, 422
        )
        self.assertEqual(self.c.get("/api/health").status_code, 200)
        self.assertEqual(
            self.c.post(
                "/api/ai/chat", json={**self.question, "question": "a" * 1201}
            ).status_code,
            422,
        )

    def test_gemini_failures(self):
        cases = [
            (APIError(code, {"error": {"message": "private", "code": code}}), expected)
            for code, expected in [
                (400, 502),
                (401, 502),
                (403, 502),
                (404, 502),
                (429, 429),
                (500, 502),
                (502, 502),
                (503, 503),
                (504, 504),
            ]
        ]
        cases += [
            (httpx.ReadTimeout("private"), 504),
            (OSError("private"), 502),
            ("", 502),
            ("{", 502),
        ]
        for value, expected in cases:
            security.windows.clear()
            call = AsyncMock()
            if isinstance(value, Exception):
                call.side_effect = value
            else:
                call.return_value = SimpleNamespace(text=value)

            @asynccontextmanager
            async def mock():
                yield SimpleNamespace(models=SimpleNamespace(generate_content=call))

            with (
                patch.dict(os.environ, {"GEMINI_API_KEY": "test-only"}),
                patch(
                    "services.gemini.genai.Client",
                    return_value=SimpleNamespace(aio=mock()),
                ),
            ):
                r = self.c.post("/api/ai/chat", json=self.question)
                self.assertEqual(r.status_code, expected, r.text)
                self.assertNotIn("private", r.text)

    def test_cached_calls_do_not_queue(self):
        from services import arxiv

        params = {"start": 0}
        key = tuple(params.items())
        with (
            patch.object(arxiv, "_cache", {key: (time.monotonic() + 30, ([], 0))}),
            patch.object(arxiv, "_lock", None),
        ):
            import asyncio

            self.assertEqual(asyncio.run(arxiv.fetch(params)), ([], 0))

    def test_profile_persistence_and_scope(self):
        route = "/api/auth/profile"
        patch_body = {
            "account_id": "unassigned",
            "display_name": "Sky Reader",
            "previous": "",
        }
        self.assertEqual(self.c.post(route, json=patch_body).status_code, 401)
        self.assertEqual(
            self.c.post("/api/auth/register", json=self.creds).status_code, 201
        )
        user = self.c.get("/api/auth/me").json()["user"]
        patch_body["account_id"] = user["id"]
        self.assertEqual(user["display_name"], "")
        self.assertEqual(self.c.post(route, json=patch_body).status_code, 200)
        self.assertEqual(self.c.post(route, json=patch_body).status_code, 409)
        for name in [" ", "n" * 61, "a\nb"]:
            self.assertEqual(
                self.c.post(
                    route, json={**patch_body, "display_name": name}
                ).status_code,
                422,
            )
        self.c.post("/api/auth/logout", json={})
        self.c.post(
            "/api/auth/register",
            json={**self.creds, "username": "next_" + secrets.token_hex(6)},
        )
        self.assertEqual(self.c.post(route, json=patch_body).status_code, 409)
        self.assertEqual(self.c.get("/api/auth/me").json()["user"]["display_name"], "")
        self.c.post("/api/auth/login", json=self.creds)
        self.assertEqual(
            self.c.get("/api/auth/me").json()["user"]["display_name"], "Sky Reader"
        )

    def test_submission_day_filter(self):
        with patch(
            "services.arxiv.fetch", new=AsyncMock(return_value=([], 0))
        ) as fetch:
            for path in ["latest?", "search?q=space&"]:
                url = "/api/research/" + path
                self.assertEqual(self.c.get(url + "day=2025-02-29").status_code, 422)
                self.assertEqual(
                    self.c.get(url + "day=2024-02-29&category=ai").status_code, 200
                )
                expr = fetch.call_args.args[0]["search_query"]
                self.assertIn("submittedDate:[202402290000 TO 202402292359]", expr)
                self.assertIn("cat:cs.AI", expr)
            self.assertIn('all:"space"', expr)

    def test_india_day_and_zone_validation(self):
        with patch(
            "services.arxiv.fetch", new=AsyncMock(return_value=([], 0))
        ) as fetch:
            for url in ["/api/research/latest?", "/api/research/search?q=space&"]:
                self.assertEqual(
                    self.c.get(url + "day=2026-01-01&zone=IST").status_code, 200
                )
                self.assertIn(
                    "submittedDate:[202512311830 TO 202601011829]",
                    fetch.call_args.args[0]["search_query"],
                )
                self.assertEqual(
                    self.c.get(url + "day=2026-01-01&zone=invalid").status_code, 422
                )
                self.assertEqual(
                    self.c.get(url + "day=0001-01-01&zone=IST").status_code, 422
                )
        self.assertEqual(self.paper["submitted_at"], "2017-06-12T17:57:34Z")

    def test_daily_limit_boundary(self):
        self.c.post("/api/auth/register", json=self.creds)
        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "offline"}),
            patch("routes.ai.generate", return_value=Answer(answer="test")),
            patch.object(settings, "DAILY", 1),
        ):
            reset = self.c.get("/api/auth/me").json()["reset_at"]
            self.assertEqual(reset % 86400, 0)
            with patch("time.time", return_value=reset - 1):
                self.assertEqual(
                    self.c.post("/api/ai/chat", json=self.question).status_code, 200
                )
                limited = self.c.post("/api/ai/chat", json=self.question)
                self.assertEqual(limited.status_code, 429)
                self.assertIn("5:30 AM IST", limited.json()["detail"])
                self.assertEqual(self.c.get("/api/auth/me").json()["used"], 1)
            with patch("time.time", return_value=reset):
                self.assertEqual(self.c.get("/api/auth/me").json()["used"], 0)
                self.assertEqual(
                    self.c.post("/api/ai/chat", json=self.question).status_code, 200
                )
