# Hosting and maintenance

This release targets a single-server, invite-only pilot. Discovery remains public. Production AI and database-backed notes require login. Pushing the repository runs checks. Hosting is a separate action.

## Deploy after GitHub checks pass

1. Check that the root contains Dockerfile, render.yaml, backend/, frontend/ and .github/. Review the plans and Singapore region in render.yaml. The example selects **paid** compute and a paid database. Review the host's cost preview before applying. No resources were provisioned to build this package.
2. On [Render](https://dashboard.render.com/), start a new Blueprint from the repository and choose the branch you pushed. The Blueprint creates a Docker web service and PostgreSQL database in the same region. The web service uses the internal connection string. Database public IP access is disabled.
3. Enter a new GEMINI_API_KEY and a private REGISTRATION_CODE of at least 20 characters in the prompted secret fields. Generate the invitation code with a password manager. Share the invitation privately only with approved researchers. Changing the invitation affects future registrations. It does not revoke existing accounts.
4. Confirm the configuration and cost, apply the Blueprint and wait for /api/ready to return HTTP 200. The app uses RENDER_EXTERNAL_URL for its permitted origin. For a custom domain set PUBLIC_ORIGIN to its exact HTTPS origin without a path and redeploy. Use one canonical origin for all sign-ins.
5. Open the site in a private browser. Search, register, save a paper, add a note and reload. Sign in on another device to verify the same account. Confirm a different account has an empty private list. Test one summary and one chat response with the new key. Inspect the usage meter. Do not submit keys as questions.
6. Automatic deployment is off in this template. After each change, review the checks, back up the database and deploy the reviewed commit from the dashboard.

For a different Docker host, build from the root with `docker build -t researchradar:2 .`. Set the variables below in the host's secret manager. Terminate HTTPS at a trusted ingress, forward to the internal PORT, and prevent direct external access to the container. The image runs as an unprivileged user. One service serves both React and FastAPI.

| Variable | Hosted configuration |
| --- | --- |
| APP_ENV | production |
| PUBLIC_ORIGIN | Required HTTPS origin unless RENDER_EXTERNAL_URL is present |
| DATABASE_URL | Private PostgreSQL URL. Use a TLS-verified connection if traversing an external network. |
| REGISTRATION_CODE | Random, private invitation code, minimum 20 characters |
| GEMINI_API_KEY | Secret. If absent, discovery still works and AI reports an unavailable configuration. |
| GEMINI_MODEL | Defaults to gemini-3.5-flash-lite. Choose a model with structured output access. |
| AI_DAILY_LIMIT / AI_SITE_LIMIT | Default 30 attempts per account and 300 per service per UTC day |
| PORT | Set by the host or default 8000 |

## Operations

- Check /api/ready every five minutes and alert after three consecutive failures. /api/health checks process availability and key presence only. Neither endpoint tests the providers. Set provider billing alerts and monitor usage separately. Request counts are not a ceiling on token charges. Failed generation attempts can consume the daily allowance.
- The application logs API routes, status and elapsed time without query strings or request bodies. Verify that your reverse proxy also avoids logging secrets, prompts and search terms. Provider errors use 502, 503 or 504. On 429, check the message for a per-minute, daily or provider limit. On 403, check the canonical origin and the invitation code.
- Keep one worker and one instance. Discovery pacing, cache and per-minute limits live in that process. PostgreSQL stores daily AI counters. A reverse proxy may cause several users to share an IP limit. Use trusted proxy configuration and edge limits before opening registration to the public. Move pacing and throttling to coordinated storage before scaling out.
- Sessions expire after seven days. A password reset invalidates existing sessions. Lost recovery codes cannot be retrieved. The app has no email identity verification. Database operators should verify identity independently before any manual account action.
- Apply security updates on a tested branch. Review Dependabot and billing alerts weekly. Before expanding beyond a small pilot, review data retention, public abuse protection, load and accessibility for the intended audience.

## Back up, restore and roll back

Use managed scheduled backups where available and verify retention. The bundled utility makes a separate copy with the active backend configuration. Run from a trusted environment with database access, Python dependencies installed, and matching PostgreSQL client tools for PostgreSQL. Use a private, encrypted destination outside Git.

```powershell
.\.venv\Scripts\python.exe ops\backup.py
```

SQLite uses the online backup API and an integrity check. PostgreSQL uses pg_dump in custom format and pg_restore to check the archive listing. The default output directory is backups/. PostgreSQL credentials come from the server environment. Backups contain sensitive records, including password hashes. Protect them as carefully as the live database. A sample schedule is daily backups with a monthly restore drill. The utility does not schedule itself.

To restore PostgreSQL, create an empty replacement database, set the standard PostgreSQL connection environment for that replacement, then run `pg_restore --exit-on-error --no-owner --no-acl --dbname=NEW_DATABASE BACKUP.dump`. Verify row counts, remove old sessions from the restored copy, and run a read-only smoke check before switching the application connection. For SQLite, stop the app, preserve the current database, and test the backup with DATABASE_URL pointed at a new copy. Never restore over the only copy.

Versioned schema changes live in backend/migrations. Append new numbered SQL files. The migration runner splits plain SQL statements at semicolons. Do not use it for procedural SQL. Back up first. For a failed release, stop writes and roll back to the last successful image if the schema is compatible. If incompatible, restore the matching backup to a separate database and point the old release there. Reconcile writes made after the backup before reopening.

[Render Blueprint reference](https://render.com/docs/blueprint-spec) · [Render environment variables](https://render.com/docs/environment-variables) · [Google key management](https://ai.google.dev/gemini-api/docs/api-key)
