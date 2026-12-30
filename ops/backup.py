"""Save a point-in-time database copy without putting credentials in command arguments."""

import os
import sqlite3
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "backend"))
from settings import DATABASE


def backup(folder):
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.umask(0o077)
    name = folder / datetime.now(UTC).strftime("researchradar-%Y%m%dT%H%M%SZ")
    if DATABASE.startswith("sqlite:///"):
        source = Path(DATABASE.removeprefix("sqlite:///")).resolve()
        if not source.is_file():
            raise SystemExit("Start the local app before taking a backup.")
        out = name.with_suffix(".sqlite3")
        with out.open("xb"):
            pass
        with (
            sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as db,
            sqlite3.connect(out) as dest,
        ):
            db.backup(dest)
            if dest.execute("pragma integrity_check").fetchone()[0] != "ok":
                raise SystemExit("Backup failed the SQLite integrity check.")
    else:
        url = urlsplit(DATABASE)
        env = {
            **os.environ,
            "PGHOST": url.hostname or "localhost",
            "PGPORT": str(url.port or 5432),
            "PGUSER": unquote(url.username or ""),
            "PGPASSWORD": unquote(url.password or ""),
            "PGDATABASE": unquote(url.path.lstrip("/")),
        }
        for key, value in parse_qsl(url.query):
            if key in ("sslmode", "sslrootcert", "sslcert", "sslkey"):
                env["PG" + key.upper()] = value
        out = name.with_suffix(".dump")
        with out.open("xb") as f:
            subprocess.run(
                ["pg_dump", "-Fc", "--no-owner", "--no-acl", "--no-password"],
                stdout=f,
                env=env,
                check=True,
            )
        subprocess.run(
            ["pg_restore", "--list", str(out)], stdout=subprocess.DEVNULL, check=True
        )
    print("Verified backup", out)


if __name__ == "__main__":
    backup(Path(sys.argv[1]) if len(sys.argv) > 1 else root / "backups")
