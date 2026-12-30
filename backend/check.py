"""Use TEST_DATABASE_URL only with a throwaway PostgreSQL database."""

import os
import tempfile
import unittest
from pathlib import Path

with tempfile.TemporaryDirectory() as work:
    os.environ.update(
        DATABASE_URL=os.getenv("TEST_DATABASE_URL")
        or "sqlite:///" + (Path(work) / "test.sqlite3").as_posix(),
        APP_ENV="local",
        GEMINI_API_KEY="",
        REGISTRATION_CODE="",
        AI_DAILY_LIMIT="30",
        AI_SITE_LIMIT="300",
    )
    suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent / "tests"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    from database import engine

    engine.dispose()
    raise SystemExit(0 if result.wasSuccessful() else 1)
