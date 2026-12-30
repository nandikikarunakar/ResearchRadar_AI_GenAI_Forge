# Defensive review

## Required before distribution

The earlier screenshot disclosed a Gemini credential. Its revocation is BLOCKED here. Revoke the exposed key, review its usage and configure a replacement only in the server environment. The archive contains a blank template. Keep private databases, exports, backups and real environment files outside Git. Run the release in a new folder to protect the old installation.

| Control | Status | Evidence and boundaries |
| --- | --- | --- |
| Password storage and recovery | PASS | Argon2id verified against a disposable password. Recovery rotates the code and invalidates prior sessions. |
| Session expiry | PASS | Expired database session rejected. Cross-tab logout tested in Chromium. |
| Account separation | PASS | Two disposable accounts, access checks on library, edit and deletion. Stale writes return 409. |
| Request controls | PASS | Missing app header and unrelated origin returned 403. Invalid names, passwords, paper links, searches and questions were rejected. |
| Hosted configuration tests | PASS | Simulated hosted mode checked invitation gate, AI login gate, Secure, HttpOnly, SameSite, frame restrictions and quotas. |
| Error privacy | PASS | Injected provider and database errors had their test details removed from responses. |
| Dependency checks | PASS | npm audit reported zero known findings. pip-audit reported zero known findings for 10 direct Python dependencies and the separate QA environment when scanned. |
| Archive hygiene | PASS | Packaging excludes local secrets, caches, runtime databases and backups. Key-pattern checks ran against included files. |
| Live deployment controls | BLOCKED | No hosted origin or live TLS environment was used. |

The profile edit route checks the signed-in user and the previous display name. Two accounts, stale updates, missing authentication and invalid names were tested against both databases.

A scan is limited to its rules and known advisories at the time of the check. The application stores note text where the database operator can read it. JSON exports contain private notes. Chat requests include the paper title and abstract plus the question and up to 12 previous messages. The provider prompt treats paper text as untrusted. Live model behaviour is BLOCKED. Use one app process with the current in-memory request limits. Review proxy address handling and backup access before hosting.

[Checks](qa/evidence/checks.json) · [Account tests](backend/tests/test_accounts.py) · [Reliability tests](backend/tests/test_reliability.py)
