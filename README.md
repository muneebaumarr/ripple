# Ripple

A hackathon prototype for coordinating blood donation with hospital oversight and verified donor impact. Ripple uses fictional records and is not an operational medical service.

## Problem and solution

Patients and families need clear updates when blood is requested. Hospital teams need visibility into stock, volunteer availability, and what has already been approved. Ripple brings those steps into one workflow. Hospital staff verify a request, check inventory, and approve outreach and appointments. Donors can respond and follow their verified impact.

## Key features

- Patient request tracking, hospital verification, and inventory reservation.
- Live Groq tool calling, hospital approval gates, and replanning after donor responses.
- Donor preferences, invitations, scheduling, and a verified donation timeline.
- Anonymous gratitude, hospital moderation, and appreciation certificates.
- A public volunteer search preview with fictional profiles and simulated responses.

## Architecture and stack

React, TypeScript, Vite and Tailwind CSS provide the frontend. FastAPI and Pydantic validate and authorize requests. Supabase Auth verifies sessions, and PostgreSQL stores workflow records, agent runs, and audit events. Groq powers a bounded tool-calling loop through a provider-independent adapter. Deterministic services enforce matching and eligibility rules. A critical action can run only after hospital approval bound to that action, and the database commits the action and approval consumption together.

## Safety and privacy

Hosted role checks use trusted server-side records. The backend connects through a restricted database login, and row-level security protects the private schema. Staff retain responsibility for clinical screening, collection, and utilization. Donor impact reflects verification records without making claims about patient outcomes. The public demo has no real outreach.

## Deployment and judging

| Resource | Status |
| --- | --- |
| Vercel frontend | Public URL pending verification |
| Vercel FastAPI backend | Public URL pending verification |
| Supabase and Groq | Hosted integration verified in Phase 06 with a local FastAPI process |

- [Two-project Vercel deployment steps and public checks](docs/deployment.md)
- [Seven-minute demonstration script](docs/demo-video-script.md)
- [Hosted integration evidence](docs/phase-06-report.md)

Sign in through the general login page using the confirmed fictional patient, hospital, and donor accounts. Start with a verified request and a stock shortage. Show the first donor decline, fresh approval for the alternative, acceptance, scheduling, and impact after staff verify utilization. Demo credentials are shared privately.

For persistent storage and real accounts, see the [Supabase project setup and fictional demo instructions](docs/phase-06-report.md#set-up-the-dedicated-supabase-project). The commands below are for the separate localhost demo configuration.

## Run the local demo in Windows PowerShell

Use two PowerShell terminals from the repository root. The deployment targets Python 3.13 and Node.js 24. The localhost demo below assumes the example configuration. If local environment files already point to hosted Supabase, use the Phase 06 setup linked above.

### Terminal 1 · FastAPI

```powershell
py -0p
if (-not (Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
if (-not (Test-Path backend/.venv/Scripts/python.exe)) {
    py -3.13 --version 2>$null
    if ($LASTEXITCODE -eq 0) { py -3.13 -m venv backend/.venv }
    else { py -3.15 -m venv backend/.venv }
}
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements-dev.txt
$env:RIPPLE_ENVIRONMENT = 'development'
$env:RIPPLE_DEMO_MODE = 'true'
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-proxy-headers --reload
```

The API health endpoint is `http://127.0.0.1:8000/api/v1/health`. FastAPI documentation is at `http://127.0.0.1:8000/docs`.

### Terminal 2 · React

```powershell
if (-not (Test-Path frontend/.env.local)) { Copy-Item frontend/.env.example frontend/.env.local }
$env:VITE_RIPPLE_DEMO = 'true'
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

Open `http://127.0.0.1:5173` and select **Join as a donor** or **I need blood**. To explore the local workflow, choose **Explore demo** in the footer. Switch between **Donor**, **Patient or family**, and **Hospital preview** within the demo. On the donor page, the **Fictional donor view** selector switches between Amina and Bilal.

Keep your existing environment files on an existing setup. If you change the frontend origin, update `RIPPLE_CORS_ORIGINS` in `backend/.env`. If you change the backend address, update `VITE_API_BASE_URL` in `frontend/.env.local`. Restart the affected server after changes.

The localhost demo stores fictional records in one FastAPI process. Records survive browser reloads and reset when the backend restarts. Keep the demo bound to localhost, run a single worker and use fictional data. For a rehearsal without a provider key, set `RIPPLE_AGENT_PROVIDER=scripted` before starting the backend.

To rehearse both workflows, first request two units of O+ red cells at Cedar Community Hospital. Verify the request, reserve both stock units and confirm each unit's use. Then submit another request for one unit with the same hospital, group and component. Record the shortage, review candidates, and prepare, approve and send the first invitation. Decline as Amina, repeat staff approval for Bilal, then accept as Bilal. Staff can schedule a future appointment, record an eligibility decision, verify collection with a unique fictional trace code and confirm use.

## Run the checks

For the hospital coordinator, configure the backend environment using the [Phase 04 provider settings](docs/phase-04-report.md#provider-configuration). Use a real provider for the hackathon demonstration. The local scripted mode is for rehearsal and automated verification.

```powershell
Push-Location backend
try { .venv/Scripts/python.exe -m pytest } finally { Pop-Location }
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
```

See the [Phase 03 report](docs/phase-03-report.md), [Phase 04 report](docs/phase-04-report.md) and [implementation plan](docs/implementation-plan.md).

## Known limitations

Public volunteer search simulates distances and responses. The coordinator advances through explicit staff actions. The database adapter serializes workflow writes and uses private table scans, which suit the hackathon demo workload. Hosted deployments need smoke checks against their actual public URLs.
