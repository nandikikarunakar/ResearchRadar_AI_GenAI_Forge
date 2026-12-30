"""Versioned, forward-only migrations. Run one app process per deployment."""

from settings import DATABASE, ROOT
from sqlalchemy import create_engine, event, text

engine = create_engine(
    DATABASE,
    pool_pre_ping=True,
    hide_parameters=True,
    connect_args={"check_same_thread": False, "timeout": 10}
    if DATABASE.startswith("sqlite")
    else {"connect_timeout": 8},
)

if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def foreign_keys(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")


def migrate():
    files = sorted((ROOT / "migrations").glob("[0-9]*.sql"))
    with engine.begin() as db:
        if db.dialect.name == "postgresql":
            db.execute(text("SELECT pg_advisory_xact_lock(68240021)"))
        db.execute(
            text("CREATE TABLE IF NOT EXISTS schema_changes(version TEXT PRIMARY KEY)")
        )
        done = set(db.execute(text("SELECT version FROM schema_changes")).scalars())
        if done - {path.name for path in files}:
            raise RuntimeError(
                "The database has newer migrations. Check the release version."
            )
        for path in files:
            if path.name not in done:
                for sql in path.read_text(encoding="utf-8").split(";"):
                    if sql.strip():
                        db.execute(text(sql))
                db.execute(
                    text("INSERT INTO schema_changes(version) VALUES(:name)"),
                    {"name": path.name},
                )


if __name__ == "__main__":
    migrate()
