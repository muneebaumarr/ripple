# Ripple

A community driven blood donation platform built around trust, kindness and verified impact.

For persistent storage and real accounts, see the [Supabase project setup and fictional demo instructions](docs/phase-06-report.md#set-up-the-dedicated-supabase-project). The commands below are for the separate localhost demo configuration.

## Run the local demo in Windows PowerShell

Use two PowerShell terminals from the repository root. Prefer Python 3.13 if the launcher lists it. This checkout was verified with Python 3.15.2 and Node.js 26.13.1.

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

The Phase 03 demo stores fictional records in one FastAPI process. Records survive browser reloads and reset when the backend restarts. Login and registration are previews. Keep the demo bound to localhost, run a single worker and use fictional data. Hosted configuration defaults to demo mode off. Phase 03 requires no Supabase credentials or LLM API key.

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
