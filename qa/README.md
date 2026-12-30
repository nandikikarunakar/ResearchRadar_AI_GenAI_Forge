# Repeating the QA checks

Use a separate disposable extraction of the project. Keep its backend/.env absent or use a blank key. Never run the test scripts against your personal account, a shared server or a production database.

## Core tests

From the project root with a Python environment containing backend/requirements.txt, run `python backend/check.py`. It uses a temporary SQLite database by default. Setting TEST_DATABASE_URL targets a disposable PostgreSQL database and writes test records. In frontend, run `npm ci`, `npm test` and `npm run build` with Node 24. Use `python qa/timing.py` for a separate live arXiv timing sample.

## Browser regression

Use a disposable local copy. The tests populate the disposable database with synthetic accounts. The browser scripts expect English labels. Install Playwright only in your QA environment. On Windows, use these PowerShell commands from the root after installing the app dependencies. Stop other apps on port 8000 before starting. Use a fresh directory for each run to avoid reusing captured data.

Open terminal one and run the following.

```powershell
$env:APP_ENV = 'local'
$env:DATABASE_URL = 'sqlite:///' + ((Join-Path $env:TEMP ("rr-" + [guid]::NewGuid() + ".sqlite3")) -replace '\\','/')
$env:GEMINI_API_KEY = ' '
python launch.py --no-browser
```

Open terminal two in the same disposable project.

```powershell
$env:RR_URL = 'http://127.0.0.1:8000'
$env:RR_CACHE = Join-Path $env:TEMP ("rr-feeds-" + [guid]::NewGuid())
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe qa/live.py
.\.venv\Scripts\python.exe qa/browser.py
.\.venv\Scripts\python.exe qa/layout.py
.\.venv\Scripts\python.exe qa/recovery.py
```

Live queries are paced. If a provider fails, repeat the capture step to fill missing results. The browser tests require all 23 files. The test suite expects the selected searches to match real records and the latest sample to contain repeated topics. Data can change. Evidence files in this copy will be overwritten. Stop terminal one with Ctrl+C when finished.

The main browser suite intentionally uses an absent key for one request and isolated response fixtures to test rendering. The recovery suite triggers two intentional render failures. Normal application code has no simulated research or AI fallback. For an actual provider check, run Check-Gemini.bat separately against your configured local installation. Confirm only if you accept potential provider charges.

## Version 2.2 checks

On the same disposable server run `python qa/header.py` from the project directory using the environment with Playwright installed. This creates a disposable test account and checks profile edits, two tabs, a failed request, retry, sign-in, live arXiv dates in both IST and UTC and responsive controls. It does not call Gemini. Run `python qa/migrate_check.py` using the backend environment for an isolated SQLite migration check.
