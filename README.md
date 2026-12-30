# ResearchRadar AI

**Discover Research. Understand Innovation.**

Find arXiv papers, read the original abstract, and ask Gemini to explain it. Keep a reading list and attach notes to papers. Version 2 is designed for a small research group using one application instance. The original laptop workflow is still available.

## Version 2.2

Stop any previous ResearchRadar server with Ctrl+C and confirm termination if asked. Keep the original installation. Run **Start-ResearchRadar.bat** inside the newly extracted folder. The browser tab and About page identify version 2.2. Opening an old desktop shortcut can still start a previous copy.

- Sign in with your existing account after copying the database as explained below. New users can choose **Sign in → Create account**. Save your recovery code privately. The original fixed initials were a placeholder and never created an account.
- Click the initials and choose **Edit profile**. Enter a display name and choose **Save changes**. The initials update immediately. Your username remains the sign-in name.
- The profile also shows the saved count, AI allowance, a link to **Saved Research** and **Sign out**.
- For earlier browser bookmarks use the same browser profile at [the local app](http://127.0.0.1:8000/?v=2.2). After signing in, open **Saved Research** and use the copy button when available. Keep your browser data.
- Use the main search field on Discover Research. The calendar defaults to India Standard Time. Choose IST or UTC and select **Show papers** to apply. The browser remembers your choice. Older bookmarks without a timestamp keep their original UTC date.
- The AI allowance resets at 5:30 AM IST (00:00 UTC). Changing the calendar time zone has no effect on the daily limit.

## Audited package

Read [the release assessment](PRODUCTION_READINESS.md) for results and limitations. [The QA guide](qa/README.md) describes how to repeat the checks. The optional **Check-Gemini.bat** runs against the local server after configuration. It requests confirmation before four potentially billable calls.

To retain an existing ResearchRadar account database, stop both installations, back up the old backend/researchradar.sqlite3 and copy it into the new backend folder before first launch. Only copy a compatible ResearchRadar database. Never overwrite another database or copy the old exposed key. Guest bookmarks remain in the original browser profile and site address.

## First run on Windows

1. Install Python 3.12 with the Windows Python launcher. Extract the whole ZIP to a **new folder**. Keep the old installation as a fallback. Stop its terminal with Ctrl+C and confirm termination if prompted.
2. Double-click **Start-ResearchRadar.bat**. It builds a virtual environment, installs the pinned top-level dependencies, creates backend/.env from the template if missing and opens [the dashboard](http://127.0.0.1:8000). Leave the terminal running. The ZIP includes a built frontend. A fresh Git clone also needs Node.js 24 to rebuild it.
3. To use AI, create a new key in [Google AI Studio](https://aistudio.google.com/apikey). Edit only the value after `GEMINI_API_KEY=` in **backend/.env**, save and restart. Use a fresh key if a previous one appeared in a screenshot, message or repository. Disable exposed keys and check their usage. Never share the .env file or paste a key into a terminal command.
4. Check [health](http://127.0.0.1:8000/api/health) and [database readiness](http://127.0.0.1:8000/api/ready). The key flag indicates presence. Test a real answer by choosing **Understand This Research** and asking a follow-up in **Ask AI**.

On macOS or Linux run `python3 launch.py` from this folder with Python 3.11 or newer and venv available. Use `--no-browser` on a terminal-only machine. Local mode is for loopback only.

## First run with your account

- **Discover Research** searches arXiv. For an author search, try `author: Ashish Vaswani`. Use up to 18 search terms, subject filters, submission date ordering and pagination. Click a title to see all authors and the abstract. Read Research links to arXiv.
- **Sign in → Create account** accepts a username and a password of 12–128 characters. Hosted registration also needs the owner's invitation code. Keep the private recovery code in a password manager. It is shown once. Forgot password uses that code, replaces it and signs out previous sessions. There is no email recovery.
- **Saved Research** works without an account in the browser. Use the same browser profile and exact address as before, including the port, to find existing bookmarks. Sign in, then choose **Copy browser bookmarks** to copy them into that account. The original guest copies remain. Repeating the copy preserves existing notes. A different website cannot read the laptop's browser storage.
- To write a private note, sign in, bookmark the paper, click its title, type in **Private note** and click **Save note** before closing the reader. A stale edit returns a conflict. Copy the unsaved text before refreshing. Each account supports 250 papers and 6,000 characters per note. **Export JSON** downloads the list, including notes. Treat the export as private.
- Accounts sync only between browsers using the same server and database. Your laptop database and a new hosted database are independent. The account menu shows daily AI use and signs you out.
- **Understand** covers the main idea, problem, method, findings, possible applications, limitations, student relevance, five takeaways and glossary. **Quick Summary** gives a sentence, five points, problem, solution, terminology and potential applications. **Ask AI** keeps separate chats per paper version in memory until reload.

## Push to GitHub

Create an empty repository in your GitHub account. For a new repository, open PowerShell in the extracted folder containing Dockerfile and README.md. Replace YOUR_USERNAME and YOUR_REPO with the repository details.

```powershell
git init -b main
git add .
git status --short
```

Review the staged paths. The template backend/.env.example and .github/workflows/checks.yml should be staged. Keep backend/.env, .venv, databases, backups, exports, raw keys and node_modules out of Git. Then run the following commands.

```powershell
git commit -m "Build ResearchRadar AI with private reading lists and a hosted configuration"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin main
```

For an existing repository, copy the source into a new branch of a clean clone and review the diff before pushing. Do not overwrite its history. The GitHub Actions workflow builds the interface, runs the tests on two databases, builds the Docker image and checks container startup. It has no publishing step. Review the Actions result before deploying.

## Development

Use separate terminals at the project root. The Windows commands below use the project environment. Do not run the launcher and development API simultaneously.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
if (!(Test-Path backend\.env)) { Copy-Item backend\.env.example backend\.env }
.\.venv\Scripts\python.exe backend\check.py
Set-Location backend
..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload --no-access-log
```

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Browse [Vite](http://localhost:5173). It proxies /api to FastAPI. To update the prebuilt laptop dashboard after UI edits, run `npm.cmd run build` from frontend and restart the launcher. Linux and macOS use .venv/bin/python and npm. Run `python backend/check.py` with the project interpreter for isolated tests. Optionally set TEST_DATABASE_URL to a disposable PostgreSQL database. It will receive test data. Never use the live database for testing.

## Design and scope

| Layer | Implementation |
| --- | --- |
| Browser | React, Vite, Tailwind, Lucide, local fonts and Fetch |
| API | FastAPI with validated inputs, provider timeouts and same-origin production requests |
| Storage | SQLAlchemy, SQLite locally and PostgreSQL when hosted. Numbered SQL migrations run at startup. |
| Authentication | Argon2id passwords, digest-only session and recovery tokens, seven-day HTTP-only cookies, secure host-only cookies in production |
| AI | Official Google Gen AI Python SDK, structured output validation and daily attempt budgets |
| Operations | Docker, optional Render Blueprint, GitHub Actions, Dependabot, health checks and a backup utility |

Only the selected title and abstract, plus the question and up to 12 recent messages for chat, go to Gemini. Private notes are stored in the database, separate from chat. They are accessible to the database operator. Do not enter confidential data. AI answers can be wrong. Check them against the source paper, which may be a preprint.

Thank you to arXiv for use of its open access interoperability. This project is independent of arXiv. Searches are sent to the [arXiv API](https://info.arxiv.org/help/api/user-manual.html). Requests are serialized at least 3.1 seconds apart with a ten-minute cache. Submission date is the original submission. Six browsing groups map to selected subject codes. Healthcare includes quantitative biology and medical physics. Trending Topics counts selected phrases in up to 50 recent abstracts and titles. Editor’s Picks retrieves hand-selected IDs. The XML fixture in tests comes from [1706.03762](https://arxiv.org/abs/1706.03762) and is never used as a live fallback.

See [DEPLOYMENT.md](DEPLOYMENT.md) for the hosting checklist, operating limits, backup and rollback. See [VERIFICATION.md](VERIFICATION.md) for the release checks and remaining work.
