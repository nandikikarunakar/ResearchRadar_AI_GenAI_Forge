# ResearchRadar AI 2.2 • Release assessment

**Deployment readiness — BLOCKED**  
The updated app opened locally and loaded 10 live arXiv papers after a clean restart. The supplied Windows computer and its Gemini environment were outside this test workspace. No site was published and no repository was changed remotely.

| Audit metric | Total |
| --- | --- |
| Features inspected | 32 |
| Button and link actions inspected | 75 |
| Bugs identified | 17 |
| Bugs fixed | 17 |
| Known unresolved bugs from this register | 0 |
| Automated checks in this release | 118 |
| Passed | 118 |
| Failed | 0 |
| Blocked checks outside the executed total | 6 |

The totals count 11 frontend tests, 22 backend tests on each of two databases, 14 browser workflow groups, 10 recovery scenarios, 24 layout combinations, 14 header checks and one local upgrade test. The browser suite replayed 23 earlier captures for regression. The header suite ran against live arXiv in this release. Timing samples, setup checks, individual assertions and reruns are excluded. Six separate checks are blocked. Passing the executed checks does not establish live AI quality or public release readiness.

| Component | Status | Evidence |
| --- | --- | --- |
| Frontend | PASS | React UI in Chromium, frontend tests, Prettier and ESLint. No unexpected errors in the main browser run. |
| Backend | PASS | FastAPI on Python 3.12. All 20 routes exercised. Ruff lint and formatting checks. |
| Database | PASS | SQLite and temporary PostgreSQL tests, startup migrations, SQLite backup integrity. PostgreSQL restored account count matched 12 of 12. |
| arXiv integration | PASS | Live calendar checks plus 23 earlier live cases including 10 specified searches, 6 categories and an expected empty search. |
| Gemini integration | BLOCKED | Three checks need a fresh key. Live explanation, quick summary and chat with follow-up. Only transport, UI and error paths were verified. |
| Production frontend build | PASS | Vite built the dashboard. HTML, JavaScript and CSS matched the served files on two local launches. |
| Launcher on Linux | PASS | Clean install with Python, new database, occupied-port refusal, source drift detection and browser restart check. |
| Windows batch launch | BLOCKED | No native Windows runtime. |
| Docker build and startup | BLOCKED | Docker unavailable. Dockerfile parsing and stage, user and command checks passed. |
| GitHub Actions execution | BLOCKED | No push authorized. Parsed the workflow and checked the job structure locally. Render YAML validated against the schema. |

## Changes in version 2.2

The earlier local ZIP used static initials. This release shows Sign in to a guest. After authentication, the avatar opens a profile with Edit profile, saved papers, AI usage and Sign out. Display-name edits survived page reload and sign-in. The calendar uses India Standard Time by default with UTC available. Its choice persists locally. The account displays the daily allowance reset as 5:30 AM IST (00:00 UTC). The backend tests verify quota rollover on each side of that boundary. The main dashboard has a single search box. The redundant category grid and extra guest sign-in button were removed. An empty search prompts for input. The new launcher opens a versioned URL to avoid reusing a stale page.

See [header checks](qa/evidence/header.json) for the browser steps. The layout checks use Chromium viewports and do not establish physical device compatibility.

## Remaining steps

1. Revoke the Gemini key previously visible in a screenshot. Extract the archive to a new folder. Stop the old server. Run **Start-ResearchRadar.bat** with Python 3.11 or newer installed. Keep its terminal open.
2. Configure a replacement key privately in **backend/.env**, restart the server and run **Check-Gemini.bat**. It asks before making four potentially billable calls. Review one paper in the browser against its abstract, all nine explanation sections, the summary and a follow-up. The script checks structure and response presence only.
3. Confirm native Windows behaviour, container startup and the CI run before publishing. For hosted use, provide an HTTPS origin, PostgreSQL, private registration code and usage limits. Protect the database and backups. Use the included deployment guide when authorized.

## Evidence inside the ZIP

Read FUNCTIONAL_AUDIT_REPORT.md, BUG_FIX_REPORT.md, BUTTON_TEST_REPORT.md, API_TEST_REPORT.md, PERFORMANCE_REPORT.md and SECURITY_REVIEW.md alongside this report. The qa/evidence folder contains screenshots and machine-readable results. The backend test harness emitted a deprecation warning about the HTTP client used by Starlette TestClient. Recheck test-client compatibility on the next dependency update.
