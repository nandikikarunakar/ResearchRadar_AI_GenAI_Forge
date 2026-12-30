"""Run on an isolated application instance. Capture genuine arXiv results for UI regression."""

import json
import os
import time
from pathlib import Path

import httpx

topics = [
    "Artificial Intelligence",
    "Machine Learning",
    "Space Technology",
    "Satellite Communication",
    "Space Debris Detection",
    "Robotics",
    "Quantum Computing",
    "Medical Imaging",
    "Renewable Energy",
    "Natural Language Processing",
]
queries = (
    [("latest", {}), ("picks", {})]
    + [("search", {"q": q}) for q in topics]
    + [
        ("latest", {"category": key})
        for key in ("ai", "cs", "health", "science", "security", "robotics")
    ]
    + [
        ("search", {"q": "author: Ashish Vaswani"}),
        ("search", {"q": "Machine Learning", "category": "ai"}),
        ("latest", {"page": 2}),
        ("latest", {"sort": "oldest", "category": "robotics"}),
        ("search", {"q": "xqzzneverfound1234zxy"}),
    ]
)
path = Path(os.getenv("RR_CACHE", "live-data"))
path.mkdir(exist_ok=True)
with httpx.Client(
    base_url=os.environ.get("RR_URL", "http://127.0.0.1:8000"),
    trust_env=False,
    timeout=48,
) as c:
    for i, (route, args) in enumerate(queries):
        file = path / f"{i}.json"
        if file.exists():
            continue
        try:
            start = time.perf_counter()
            res = c.get("/api/research/" + route, params=args)
            elapsed = time.perf_counter() - start
            data = res.json()
            if res.status_code != 200:
                print(
                    i, route, args, res.status_code, data.get("detail", ""), flush=True
                )
                continue
            rows = data["items"]
            assert bool(rows) == (i != len(queries) - 1)
            assert all(
                r["authors"]
                and r["abstract"]
                and r["url"].startswith("https://arxiv.org/abs/" + r["id"])
                and r["published"]
                for r in rows
            )
            if route != "picks":
                dates = [r["published"] for r in rows]
                assert dates == sorted(dates, reverse=args.get("sort") != "oldest")
            hit = (
                any(any("Vaswani" in a for a in p["authors"]) for p in rows)
                if i == 18
                else None
            )
            cached = time.perf_counter()
            assert c.get("/api/research/" + route, params=args).json() == data
            file.write_text(
                json.dumps(
                    dict(
                        route=route,
                        args=args,
                        data=data,
                        ms=round(elapsed * 1000),
                        cached=round(1000 * (time.perf_counter() - cached), 1),
                    )
                )
            )
            print(i, args, len(rows), round(elapsed, 1), hit, flush=True)
        except Exception as e:
            print(i, route, args, type(e).__name__, flush=True)

missing = [i for i in range(len(queries)) if not (path / f"{i}.json").exists()]
if missing:
    raise SystemExit(f"BLOCKED - Missing captures {missing}. Retry the capture step.")
