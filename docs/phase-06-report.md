# Phase 06 Supabase integration

The migration, PostgreSQL adapter, Supabase Auth integration and fictional account seeder are implemented on `feature/app`. After fetching origin, the branch and `origin/develop` were at the same commit, `f8aeaf4`. The current changes are local. The migration is applied to the hosted Supabase project.

## Database and authorization

- [Initial migration](../supabase/migrations/202612050001_ripple.sql) creates a private `ripple` schema linking Auth users, staff membership, hospitals, donor profiles, blood requests, inventory, outreach, collection, utilization, gratitude, agent runs, receipts and audit. Appointments live with invitations. Reservations live with physical inventory units. Notifications and certificates are projections from persisted invitation, donation and utilization records. Approvals, tool events, run leases and donor observations are stored in the agent run, which commits with the affected operation.
- [PostgreSQL repository](../backend/app/adapters/postgres.py) reuses the existing repository interfaces and domain services. A PostgreSQL transaction with an advisory lock serializes the existing read, validate and write boundary. Critical writes, audit and command receipts commit or roll back together. The database also enforces keys, foreign keys, per-hospital trace uniqueness and one utilization per component. Provider calls continue outside the database transaction.
- [Supabase Auth](../backend/app/adapters/supabase_auth.py) resolves access tokens with Supabase and obtains the role, hospital and clinical qualification from PostgreSQL. Signup metadata can initialize donor or patient only. Hospital access requires a trusted profile and staff membership. Routes enforce the authenticated role and existing ownership checks. The React client handles sign in, registration, sign out, session restoration, role redirects and first-time donor details. [Supabase password authentication](https://supabase.com/docs/guides/auth/passwords)
- Every workflow table has RLS enabled. Anonymous and authenticated browser roles have no private schema privilege, and the runtime role has no profile or membership write grant. Production requires TLS and a runtime role without ownership or RLS bypass. The memory adapter and loopback demo identities remain available for local tests. [Supabase RLS](https://supabase.com/docs/guides/database/postgres/row-level-security)

## Set up the dedicated Supabase project

1. Create a project for fictional records. In **Connect**, copy the **Session pooler** connection URI on port `5432`. Replace the password placeholder with the URL encoded database password. Preserve a single `?` in the query string and set `sslmode=require`. Use the owner URI for migrations and seeding. Use a separate runtime login for deployment. [Supabase connection methods](https://supabase.com/docs/guides/database/connecting-to-postgres)
2. In the project's SQL Editor, apply [the versioned migration](../supabase/migrations/202612050001_ripple.sql) once. If the Supabase CLI is already linked to the dedicated project, use `supabase db push` instead and use that migration workflow consistently. Keep `ripple` out of the Data API exposed schemas.
3. Provision a login such as `ripple_backend` and grant it only membership in `ripple_runtime`. Use the database owner's `psql` session if available, with `CREATE ROLE ripple_backend LOGIN;`, `GRANT ripple_runtime TO ripple_backend;` and `\password ripple_backend` to set the password interactively. In production, replace `postgres.<project-ref>` in the Session pooler URI with `ripple_backend.<project-ref>` and encode its own password. Keep the owner URI out of the application runtime.
4. In **Settings → API Keys**, copy the project's `sb_publishable_…` key. If using the seed command, create a separate `sb_secret_…` key available only to the seed process. Obtain the project HTTPS URL from **Connect**. In **Authentication → URL Configuration**, set the frontend site URL and allow its exact `/login` confirmation redirect. Enable the email and password provider and configure confirmation email delivery for public registration. [Supabase API keys](https://supabase.com/docs/guides/api/api-keys) · [Supabase redirect URLs](https://supabase.com/docs/guides/auth/redirect-urls)

| Location | Required configuration |
| --- | --- |
| `backend/.env` | `RIPPLE_SUPABASE_URL`, `RIPPLE_SUPABASE_PUBLISHABLE_KEY`, `RIPPLE_DATABASE_URL`, `RIPPLE_DEMO_MODE=false`, and `RIPPLE_FICTIONAL_RECORDS=true` for the dedicated hackathon project. |
| Backend execution | Use `RIPPLE_ENVIRONMENT=development` for local verification with loopback CORS. Set `RIPPLE_ENVIRONMENT=production` for deployment, with `RIPPLE_CORS_ORIGINS=["https://<frontend-host>"]` and the restricted runtime URI. |
| Backend Groq | `RIPPLE_AGENT_PROVIDER=openai_compatible`, `RIPPLE_AGENT_BASE_URL=https://api.groq.com/openai/v1`, `RIPPLE_AGENT_MODEL=openai/gpt-oss-120b` and the existing `RIPPLE_AGENT_API_KEY`. Keep the provider key server side. |
| `frontend/.env.local` | `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` use the public values above. Set `VITE_RIPPLE_DEMO=false` and `VITE_API_BASE_URL=http://127.0.0.1:8000/api/v1` locally, or the deployed HTTPS API origin with the `/api/v1` path. |
| Seeder process only | `RIPPLE_SEED_DATABASE_URL` (owner Session pooler URI), `RIPPLE_SUPABASE_SECRET_KEY` (project secret API key) and four distinct passwords, at least 16 characters each, in `RIPPLE_DEMO_AMINA_PASSWORD`, `RIPPLE_DEMO_BILAL_PASSWORD`, `RIPPLE_DEMO_PATIENT_PASSWORD` and `RIPPLE_DEMO_HOSPITAL_PASSWORD`. Store these in a secure local environment and clear them after seeding. |

## Seed and open the demo

Set the seeder variables in the PowerShell process, then run from the repository root.

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m app.adapters.seed_supabase
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another PowerShell window, run from the repository root.

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open `http://127.0.0.1:5173/login`. The fictional accounts are `amina@ripple-demo.example.com`, `bilal@ripple-demo.example.com`, `patient@ripple-demo.example.com`, and `hospital@ripple-demo.example.com`. Share the chosen passwords privately with judges. Use distinct browser profiles for concurrent roles. The seed command can run again without duplicating accounts, starter units, hospitals or donor profiles. It updates demo account passwords and preserves used or reserved stock. For another clean run, prepare fresh fictional stock in the dedicated verification environment.

## Deployment configuration

| Service | Configuration |
| --- | --- |
| Backend build and start | Use Python 3.13 or later. From the repository root, build with `pip install -r backend/requirements.txt` and start with `uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port "$PORT"` on a Linux host. Point liveness at `/api/v1/health` and readiness at `/api/v1/ready`. |
| Backend runtime | Set `RIPPLE_ENVIRONMENT=production`, `RIPPLE_DEMO_MODE=false`, `RIPPLE_FICTIONAL_RECORDS=true`, `RIPPLE_CORS_ORIGINS=["https://<frontend-host>"]`, the project URL and publishable key, the restricted `RIPPLE_DATABASE_URL`, and the Groq settings listed above. Populate secrets in the backend host's environment settings. |
| Frontend build and routing | From `frontend/`, run `npm ci` then `npm run build`. Publish `dist/` and rewrite client routes to `index.html`. Set `VITE_API_BASE_URL=https://<backend-host>/api/v1`, `VITE_RIPPLE_DEMO=false`, and the public Supabase URL and publishable key before building. |
| Supabase Auth | Set the hosted frontend URL as the Site URL and allow the exact frontend `/login` confirmation redirect. Demo accounts already have confirmed email addresses. |

## Verification and release gate

- Local automation passed: **53 backend tests**, **21 frontend tests**, TypeScript checks, the Vite production build and `pip check`. The backend emitted two existing dependency deprecation warnings. Installed integration dependencies were psycopg 3.3.9 and Supabase JS 2.120.0.
- The migration applied to a local PostgreSQL engine in PGlite with a minimal Supabase Auth schema fixture. Verification confirmed RLS on all 14 tables, no private schema access for anonymous or authenticated browser roles, and public signup claiming a hospital role mapped to patient. FastAPI and psycopg ran both coordinator scenarios with the scripted provider against that database, including approval replay rejection, donor decline, replanning and appointment approval. A separate persistent run verified staff eligibility, collection, utilization, donor impact, gratitude moderation, scoped visibility and the certificate. A newly created FastAPI application and repository read the stored request and impact records.
- The hosted Supabase Auth endpoint was reachable with the configured project settings and returned HTTP 401 for a request without a session. An authenticated Groq request returned HTTP 200 with a native `check_inventory` tool call using fictional input. This was an isolated provider probe. After switching the local configuration to hosted mode, 53 backend tests and the production frontend build passed again. Vite reported a 556.52 kB minified JavaScript chunk with the Supabase client enabled.
- Hosted PostgreSQL connected over TLS and applied `202612050001_ripple.sql` through the owner connection. This direct execution did not write a Supabase CLI migration history entry. If switching this project to CLI migrations, mark the version as applied before pushing later migrations. The hosted database confirmed RLS on all 14 tables and denied private schema privileges to browser roles. The seed command created or updated four fictional Supabase Auth accounts. All four signed in with passwords and returned their expected trusted backend roles. The backend rejected a local demo bearer token and denied a patient's inventory request.
- A restricted runtime login passed the production repository readiness check. With production settings, FastAPI returned HTTP 200 from `/api/v1/ready`, recognized the hosted patient session, returned HTTP 403 for patient inventory access, and returned HTTP 401 for a localhost demo bearer token. The deployment URI is in the ignored `backend/.local/hosted-runtime.env` file. The generated demo passwords are in the ignored `backend/.local/hosted-demo.env` file.
- The live Groq shortage scenario passed against hosted Supabase with `openai/gpt-oss-120b`. The initial approval and tool history matched after terminating and restarting the FastAPI process. Both donor inboxes stayed unchanged before approval. A donor's approval attempt returned HTTP 403, the staff approval replay returned HTTP 409, and the other donor's attempt to accept the first invitation returned HTTP 404. After the first donor declined, the coordinator replanned, obtained fresh staff approval and dispatched the alternative invitation. The alternative accepted. Staff approved the appointment, the coordinator applied it, and the run entered `waiting_hospital`.
- The run recorded 12 native tool executions: `check_inventory`, `search_donors`, `request_outreach_approval` and `send_approved_invitation` for each outreach attempt, followed by `get_verified_request`, `check_fulfillment`, `propose_appointment` and `apply_approved_action`. Backend records were read through the coordinator API. The browser UI and hosted clinical follow-through were outside this targeted run.
- After verification, the temporary stock hold was cancelled through the workflow service. Both seeded red cell units are available again for the demonstration.

### Deployment smoke checks still to run

- Check `GET /api/v1/health` for liveness and `GET /api/v1/ready` for database and deployment readiness. Check actual Auth separately by signing in with each account, reloading to restore the session, signing out, and trying a route from another role. A new signup that claims hospital authority must still resolve to a public role.
- For stock fulfillment, sign in as the patient and submit an O positive red cell request at Cedar for two units. Verify it as hospital staff, advance the coordinator, review and approve the reservation, and record utilization. Before approval verify the count is zero. Afterward verify replay is rejected and no donor was contacted.
- For donor shortage, leave the stock units consumed, submit another compatible request, verify it and advance the coordinator. Approve the first invitation, sign in as that donor and decline it. Verify a donor response event, replanning and a distinct approval for the alternative donor. Have the alternative accept and approve the proposed appointment. Staff record eligibility, collection and utilization. Check notifications, gratitude moderation and certificate viewing for the correct donor.
- Restart the backend while an approval is pending, then check that the request, tool events and approval survive. Repeat after fulfillment and gratitude moderation. Verify a non-owner cannot see the donation or certificate, a donor cannot view hospital endpoints, and ordinary Supabase browser credentials cannot access the private schema.

The current MVP uses a single application advisory lock and applies existing Python predicates to private table scans. The verified production configuration is ready for a fictional demo deployment. Run the deployment smoke checks against the final public URLs before handing the app to judges.
