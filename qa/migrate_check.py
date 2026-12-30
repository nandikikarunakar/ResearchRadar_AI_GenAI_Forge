"""Test an in-place upgrade on a disposable schema from the previous release."""

import os
import sqlite3
import sys
import tempfile
from pathlib import Path

backend = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(backend))
with tempfile.TemporaryDirectory() as folder:
    file = Path(folder) / "test.sqlite3"
    os.environ.update(
        APP_ENV="local", DATABASE_URL="sqlite:///" + file.as_posix(), GEMINI_API_KEY=""
    )
    with sqlite3.connect(file) as db:
        db.executescript((backend / "migrations/001_accounts.sql").read_text())
        db.executescript("""
        CREATE TABLE schema_changes(version TEXT PRIMARY KEY);
        INSERT INTO schema_changes VALUES('001_accounts.sql');
        INSERT INTO accounts VALUES('u','example','fixture','placeholder',0);
        INSERT INTO papers VALUES('u','p','{}','preserve this note',3,0);
        """)
    db.close()
    from database import engine, migrate

    migrate()
    migrate()
    engine.dispose()
    with sqlite3.connect(file) as db:
        assert db.execute("SELECT username,display_name FROM accounts").fetchall() == [
            ("example", "")
        ]
        assert db.execute("SELECT owner,note,revision FROM papers").fetchall() == [
            ("u", "preserve this note", 3)
        ]
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    db.close()
print("PASS - existing profile, note and revision after two migration runs")
