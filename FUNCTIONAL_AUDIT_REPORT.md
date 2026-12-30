# ResearchRadar AI functional audit

Reviewed the existing production source and retained its visual language, account model and API structure. Changes were made on a copy. The original archive and the user's computer were untouched. No production data was loaded.

| Feature | Status | Scope or evidence |
| --- | --- | --- |
| Profile editing | PASS | Name, initials, cancelled edits and persistent updates on two tabs |
| Calendar and date filters | PASS | Live IST and UTC queries, time zone persistence and combined keyword search in Chromium |
| Database upgrade | PASS | Two migrations on a disposable previous-version SQLite schema with an account and private note |
| Dashboard and current date | PASS | Dashboard capture, date rendered by browser |
| Category navigation | PASS | Six categories in one navigation menu |
| Main search | PASS | One search form. Application no longer intercepts browser shortcuts |
| Topic and author search | PASS | Ten live terms plus author field |
| Subject filters | PASS | Combined AI and Machine Learning query |
| Sort order | PASS | Newest and oldest dates |
| Pagination | PASS | Next and Previous |
| Browser history | PASS | Refresh, Back and Forward |
| Trending topics | PASS | Topic selection, sort reset and retry |
| Editor’s Picks | PASS | Three live records and correct reader titles |
| About | PASS | Return to discovery |
| Paper reader | PASS | Authors, abstract and original links |
| Guest bookmarks | PASS | Save, reload and removal |
| Registration and sign-in | PASS | Account and code acknowledgement |
| Logout and expiry | PASS | Two browser tabs and expired session |
| Recovery | PASS | Token rotation and previous-session rejection |
| Account isolation | PASS | Read, edit and remove checks |
| Account bookmarks and import | PASS | Double activation, copy and persistence |
| Private notes | PASS | Draft retention, confirmation, edit and deletion |
| Library export | PASS | Downloaded JSON checked against edited note |
| Tutor UI and history | PASS | Isolated transport, 9 explanation and 6 summary sections, 6 suggestions, history and retry |
| AI usage controls | PASS | Usage, invalid requests and quota rollover at 5:30 AM IST |
| Network and UI recovery | PASS | Interrupted connection, late search and induced render failure |
| Desktop layouts | PASS | 24 CSS viewport and pixel ratio combinations |
| Storage and backups | PASS | SQLite backup integrity and PostgreSQL count after restore |
| Packaged startup | PASS | Fresh install, drift detection and restart on Linux |
| Live explanation | BLOCKED | Fresh key required |
| Live quick summary | BLOCKED | Fresh key required |
| Live conversation and follow-up | BLOCKED | Fresh key required |

## Test design

The FastAPI server served the Vite production build. The browser suite used real local accounts on a disposable SQLite database and replayed recorded arXiv data for deterministic checks. The topic-link test checked query selection. The recovery suite deliberately induced browser failures. The clean restart test separately opened the unmodified dashboard with a live feed. Test-only AI fixtures exercised rendering, follow-ups and failure recovery. They are absent from the application bundle.

Browser checks cover desktop Chromium. Layout tests emulate 80%, 100%, 125% and 150% zoom through the CSS viewport and pixel ratio across six resolutions. They check for overflow, obstructed controls, reader bounds and drawer actions. Native zoom on Windows, assistive technology and other browser engines are NOT TESTED. Keyboard focus, Enter and Escape were exercised.

[Live restart](qa/evidence/restart.png) · [Dashboard](qa/evidence/dashboard.png) · [Compact layout](qa/evidence/compact.png) · [Saved note](qa/evidence/saved-note.png)

[Browser](qa/evidence/browser.json) · [Recovery](qa/evidence/recovery.json) · [Layouts](qa/evidence/layouts.json) · [Controls](BUTTON_TEST_REPORT.md) · [Defects](BUG_FIX_REPORT.md) · [API](API_TEST_REPORT.md)
