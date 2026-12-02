<!-- genvibe-memory covers:0UKYqWIc16r102pY -->
## What this app is
- Python Quest, an Expo Router / React Native app. Target repository: `https://github.com/JoseJesusNetero/python-quest-teste`; earlier clone: `https://github.com/JoseJesusNetero/python-quest-fork.git`.

## Working (confirmed)
- TypeScript check completed with exit code 0: `npx tsc --noEmit -p .` (check: command exit 0).
- Page `/` passed a crash check with no crash or failed backend request, including after the latest changes (check: crash check on `/`).
- Backend/database test commands, including a test using `DATABASE_PATH=/tmp/pq_test.db`, exited 0 (check: backend/database/API commands exited 0).

## Claimed, not yet confirmed
- Repository import into `/home/project`: agent reports 57 files and 25 image/binary assets.
- `npm install` and `npm run start` were attempted; app launch is not confirmed.
- Agent reports migrating the backend to Java Spring Boot with local H2 at `backend/data/pythonquestdb`, removing Supabase, Flask, and SQLite, and adding authentication, email confirmation, profile, and XP functionality.
- Agent claims Java backend includes Controllers, Services, JPA Repositories, DTOs, Mapper, CORS configuration, and automatic H2 database creation.
- Agent claims registration checks unique email/username, matching passwords, and a six-character minimum; login distinguishes missing email and incorrect password. Email confirmation tokens are stored in the database; without SMTP, the link is printed in the terminal and the app offers “Modo de teste local”; `PQ_AUTO_CONFIRM=true` skips confirmation.
- Agent claims XP synchronization was corrected and visual changes applied, including a centered login/signup header and navy palette. Details and behavior are unconfirmed.
- Reported changed Java files include `backend/pom.xml`, `backend/src/main/resources/application.properties`, and Java sources under `backend/src/main/java/com/pythonquest/` (including application, config, model, repository, DTO, mapper, and exception packages).

## Open bugs
—

## Design
- Login/signup described as navy and gold; latest agent claims a navy palette and horizontally centered header block with `print("Python Quest")`, title, and subtitle.

## Structure
- Expo Router app; latest reported backend is under `backend/`, with Spring Boot entry point `PythonQuestApplication.java`.
- Earlier reported backend entry point was `app.py`, dependencies `requirements.txt`, and startup script `scripts/start.js`; their current status is unconfirmed.

## User preferences & rules
- Latest request: migrate to Java Spring Boot with autonomous local database, fix XP synchronization, and adjust the React Native/Expo interface. This supersedes the earlier Python Flask/FastAPI and local SQLite backend preference.
- Center the login/signup header block horizontally; requested items include `print("Python Quest")`, the “Python Quest” title, and subtitle.
- Earlier requests: registration password fields must match; dynamic profile, placeholders, `AuthProvider`, login/signup, route protection, profile data, logout, lesson XP syncing, clear email-confirmation notices, warning before confirmation, and automatic login after confirmation.
