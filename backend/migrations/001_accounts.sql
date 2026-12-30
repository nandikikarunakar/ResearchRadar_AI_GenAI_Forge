CREATE TABLE accounts (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    passhash TEXT NOT NULL,
    recovery TEXT NOT NULL UNIQUE,
    created BIGINT NOT NULL
);
CREATE TABLE sessions (
    digest TEXT PRIMARY KEY,
    owner TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    expires BIGINT NOT NULL
);
CREATE INDEX session_owner ON sessions(owner);
CREATE INDEX session_expiry ON sessions(expires);
CREATE TABLE papers (
    owner TEXT NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    paper_id TEXT NOT NULL,
    record TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    revision INTEGER NOT NULL DEFAULT 1,
    saved_at BIGINT NOT NULL,
    PRIMARY KEY (owner, paper_id)
);
CREATE TABLE daily_requests (
    scope TEXT NOT NULL,
    day INTEGER NOT NULL,
    used INTEGER NOT NULL,
    PRIMARY KEY (scope, day)
);
