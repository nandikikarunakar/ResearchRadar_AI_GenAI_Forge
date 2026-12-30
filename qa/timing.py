"""Time a real request in process, separating arXiv HTTP time from application work."""

import json
import os
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
with tempfile.TemporaryDirectory() as folder:
    os.environ.update(
        APP_ENV="local",
        DATABASE_URL="sqlite:///" + (Path(folder) / "qa.sqlite3").as_posix(),
        GEMINI_API_KEY="",
    )
    from database import engine
    from main import app

    original = httpx.AsyncClient.get
    external = []

    async def timed(*args, **kwargs):
        start = time.perf_counter()
        response = await original(*args, **kwargs)
        external.append((time.perf_counter() - start) * 1000)
        return response

    with TestClient(app) as c, patch.object(httpx.AsyncClient, "get", timed):
        times = []
        for i in range(2):
            start = time.perf_counter()
            r = c.get("/api/research/search", params={"q": "Machine Learning"})
            times.append((time.perf_counter() - start) * 1000)
            assert r.status_code == 200 and r.json()["items"]
        assert len(external) == 1
        data = dict(
            total_ms=times[0],
            http_ms=external[0],
            remaining_ms=times[0] - external[0],
            cache_ms=times[1],
        )
        data = {k: round(v, 2) for k, v in data.items()}
        print(data)
        (root / "qa/evidence/timing.json").write_text(json.dumps(data, indent=2))
    engine.dispose()
