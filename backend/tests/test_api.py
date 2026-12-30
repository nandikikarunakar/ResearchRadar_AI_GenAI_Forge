"""Offline contract checks. The SDK uses an in-memory transport, never an API key."""

import json
import os
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from fastapi import HTTPException
from fastapi.testclient import TestClient
from google import genai
from google.genai import types
from main import app
from services import arxiv

PAPER = {
    "title": "Attention Is All You Need",
    "abstract": "The dominant sequence transduction models are based on complex recurrent or convolutional neural networks that include an encoder and a decoder.",
}


class Contract(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, headers={"X-ResearchRadar": "1"})
        from database import migrate

        migrate()

    def test_no_key(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            self.assertFalse(self.client.get("/api/health").json()["gemini_configured"])
            for action in ["understand", "summarize", "chat"]:
                payload = (
                    PAPER
                    if action != "chat"
                    else {**PAPER, "question": "What is the method?"}
                )
                r = self.client.post("/api/ai/" + action, json=payload)
                self.assertEqual(r.status_code, 503)
                self.assertIn("backend/.env", r.json()["detail"])

    def test_validation(self):
        for suffix in [
            "search?q=%20",
            "search?q=!!!",
            "latest?page=0",
            "latest?sort=wrong",
            "latest?category=bad",
        ]:
            self.assertEqual(
                self.client.get("/api/research/" + suffix).status_code, 422
            )
        self.assertEqual(
            self.client.post(
                "/api/ai/chat", json={**PAPER, "question": " "}
            ).status_code,
            422,
        )
        self.assertEqual(
            self.client.post(
                "/api/ai/chat", json={}, headers={"origin": "https://example.org"}
            ).status_code,
            403,
        )
        self.assertEqual(len(self.client.get("/api/research/categories").json()), 6)

    def test_arxiv_error_and_retry(self):
        with patch.object(
            arxiv,
            "fetch",
            new=AsyncMock(side_effect=[HTTPException(504, "Please retry."), ([], 0)]),
        ) as fetch:
            url = (
                "/api/research/search?q=machine+learning&category=ai&sort=oldest&page=2"
            )
            self.assertEqual(self.client.get(url).status_code, 504)
            self.assertEqual(self.client.get(url).json()["items"], [])
            params = fetch.call_args.args[0]
            self.assertEqual(params["start"], 10)
            self.assertIn("cat:cs.AI", params["search_query"])
            self.assertEqual(params["sortOrder"], "ascending")

    def test_arxiv_parser(self):
        from pathlib import Path

        rows, total = arxiv.parse(Path(__file__).with_name("paper.xml").read_bytes())
        self.assertGreaterEqual(total, 1)
        self.assertEqual(rows[0].id, "1706.03762")
        self.assertEqual(rows[0].title, PAPER["title"])
        self.assertEqual(rows[0].authors[0], "Ashish Vaswani")
        self.assertTrue(rows[0].url.startswith("https://arxiv.org/abs/"))
        with self.assertRaises(ValueError):
            arxiv.parse(b"<html/>")

    def test_sdk_contract(self):
        calls = []

        def respond(request):
            data = json.loads(request.content)
            calls.append(data)
            schema = data["generationConfig"]["responseJsonSchema"]
            fields = schema["properties"]
            result = {key: "schema test" for key in fields}
            for key in ("takeaways", "points"):
                if key in fields:
                    result[key] = ["schema test"] * 5
            for key in ("terminology", "glossary"):
                if key in fields:
                    result[key] = [{"term": "test", "meaning": "test"}]
            if len(calls) == 4:
                result = {}
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {
                            "content": {
                                "role": "model",
                                "parts": [{"text": json.dumps(result)}],
                            },
                            "finishReason": "STOP",
                        }
                    ]
                },
            )

        actual_client = genai.Client

        def offline(**kwargs):
            return actual_client(
                api_key="test-only",
                http_options=types.HttpOptions(
                    async_client_args={
                        "transport": httpx.MockTransport(respond),
                        "trust_env": False,
                    }
                ),
            )

        with (
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-only"}),
            patch("services.gemini.genai.Client", side_effect=offline),
        ):
            for action in ("understand", "summarize", "chat", "chat"):
                payload = (
                    PAPER
                    if action != "chat"
                    else {
                        **PAPER,
                        "question": "Explain it.",
                        "history": [{"role": "user", "text": "What is attention?"}],
                    }
                )
                r = self.client.post("/api/ai/" + action, json=payload)
                self.assertEqual(r.status_code, 502 if len(calls) == 4 else 200, r.text)
                self.assertEqual(
                    json.loads(calls[-1]["contents"][0]["parts"][0]["text"]), payload
                )
            self.assertEqual(len(calls), 4)


if __name__ == "__main__":
    unittest.main()
