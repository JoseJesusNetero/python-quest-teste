<!-- genvibe-memory covers:OuihVtmYYhWoFatV -->
## What this app is
- Python Quest, an Expo Router app. Target repository: `https://github.com/JoseJesusNetero/python-quest-teste`; earlier clone: `https://github.com/JoseJesusNetero/python-quest-fork.git`.

## Working (confirmed)
- TypeScript check completed with exit code 0: `npx tsc --noEmit -p .` (check: command exit 0).
- Page `/` passed a crash check with no crash or failed backend request, including after the latest changes (check: crash check on `/`).
- Latest backend/database test commands, including a test using `DATABASE_PATH=/tmp/pq_test.db`, exited 0 (check: backend/database/API commands exited 0).

## Claimed, not yet confirmed
- Latest repository import into `/home/project`: agent reports 57 files plus 24 image/binary assets.
- Setup attempted with `npm install` and `npm run start`; app launch is not confirmed.
- Agent claims Python Flask backend in `app.py` creates `database.db` at the project root and manages `users`, `profiles`, `xp_events`, `sessions`, `email_tokens`, and `email_outbox`; older databases are migrated.
- Agent claims Supabase code, keys, `.env`, and `supabase/` were removed; accounts, profiles, XP, and sessions are stored locally. Removal is unconfirmed.
- Agent claims SQL errors and malformed requests return JSON in Portuguese and write failures roll back.
- Earlier agent claims: registration validates matching password fields and duplicate emails; passwords use `werkzeug.security` hashes; login distinguishes missing email, incorrect password, and unconfirmed email; confirmation tokens are stored in SQLite. Email delivery was described as conditional on `SMTP_HOST`, otherwise printing a link in the terminal and offering it through a UI button. Latest implementation status is unconfirmed.
- Latest reported changed files: `app.py`, `src/lib/supabase.ts`, `src/lib/authLink.ts`, `supabase`, `.env`, `database.db`, `.gitignore`, `src/lib/progress.ts`, `scripts/start.js`, `README.md`.
- Earlier Supabase auth/profile/route-guard/login/signup/logout and lesson 1–5 XP changes were claimed; real Supabase behavior was untested and the latest request supersedes that backend approach.
- Profile progress was described as assuming 500 XP per level; unconfirmed.

## Open bugs
—

## Design
- Login/signup described as navy and gold.

## Structure
- Expo Router app; reported Python backend entry point `app.py`, dependencies `requirements.txt`, startup script `scripts/start.js`.
- Earlier migration paths: `supabase/migrations/python_quest_schema.sql` and `supabase/migrations/email_registered_fn.sql`; latest agent claims the `supabase/` folder was removed, unconfirmed.

## User preferences & rules
- Use a Python backend (Flask or FastAPI) and native local SQLite; automatically create the database file at the project root on first startup.
- Remove external cloud services such as Supabase from authentication and persistence.
- Registration must validate that the two password fields match.
- Earlier requests: dynamic user profile, placeholders, `AuthProvider`, login/signup, route protection, profile data, logout, lesson XP syncing, clear email-confirmation notices, warning before confirmation, and automatic login after confirmation.
