<!-- genvibe-memory covers:bVYXSobkQO3BGGPh -->
## What this app is
- Python Quest, an Expo Router app. The user’s latest target repository is `https://github.com/JoseJesusNetero/python-quest-teste`; the existing memory records the earlier clone as `https://github.com/JoseJesusNetero/python-quest-fork.git`.

## Working (confirmed)
- TypeScript check completed with exit code 0: `npx tsc --noEmit -p .` (check: command exit 0).
- Page `/` passed a crash check with no crash or failed backend request (check: crash check on `/`).
- After the latest change, page `/` passed a crash check with no crash or failed backend request (check: crash check on `/`).

## Claimed, not yet confirmed
- Repository import into `/home/project`: agent reports 46 files plus 24 image/binary assets; earlier count was 38 files plus 21 assets.
- Setup attempted with `npm install` and `npm run start`; app launch not confirmed.
- Earlier agent claims: Supabase auth, profiles, route guard, login/signup, profile logout, and +100 XP on correct answers for lessons 1–5. Real Supabase behavior was untested.
- Earlier agent claims: confirmation notices, Portuguese auth errors, resend countdown, confirmation callback, and Supabase migrations. Database changes were not confirmed; latest TypeScript check failed with exit 2.
- Latest request is to replace cloud authentication with a Python Flask or FastAPI backend and local SQLite. Agent claims `app.py` creates `database.db` at the project root, with user, email-token, and session tables; `requirements.txt` installs dependencies.
- Agent claims registration validates matching password fields and duplicate emails, passwords use `werkzeug.security` hashes, login distinguishes missing email, incorrect password, and unconfirmed email, and confirmation tokens are stored in SQLite. Email delivery is claimed conditional on `SMTP_HOST`; otherwise the link is printed in the terminal and offered through a UI button.
- Agent reports connecting the app to the backend and adding a start command. Files reported changed: `app.py`, `requirements.txt`, `scripts/start.js`, `metro.config.js`, `src/lib/api.ts`, `src/context/AuthContext.tsx`, `src/lib/authErrors.ts`, `src/lib/supabase.ts`, `src/lib/authLink.ts`, `supabase`, `.env`, `package.json`, `src/app/(tabs)/profile.jsx`, `src/app/login.tsx`. Implementation not functionally confirmed.

## Open bugs
—

## Design
- Login/signup described as navy and gold.
- Earlier agent says profile progress assumes 500 XP per level; latest status unconfirmed.

## Structure
- Expo Router app; reported backend entry point `app.py`, dependencies `requirements.txt`, and startup script `scripts/start.js`.
- Earlier Supabase migration paths: `supabase/migrations/python_quest_schema.sql` and `supabase/migrations/email_registered_fn.sql`; latest agent reports changes to `supabase` but exact removal is unconfirmed.

## User preferences & rules
- Latest request: remove external cloud services such as Supabase from authentication; use a locally managed SQLite database and Python backend (Flask or FastAPI), automatically creating a database file at the project root.
- Registration must validate that the two password fields match.
- Earlier requests: real Supabase authentication, dynamic user profile, placeholders, `AuthProvider`, login/signup, route protection, profile data, logout, lesson XP syncing, clear email-confirmation notices, warning before confirmation, and automatic login after confirmation.
