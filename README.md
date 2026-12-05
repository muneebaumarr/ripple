# Ripple

A community driven blood donation platform built around trust, kindness and verified impact.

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
backend/.venv/Scripts/python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```

The API health endpoint is `http://127.0.0.1:8000/api/v1/health`. FastAPI documentation is at `http://127.0.0.1:8000/docs`.

### Terminal 2 · React

```powershell
if (-not (Test-Path frontend/.env.local)) { Copy-Item frontend/.env.example frontend/.env.local }
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

Open `http://127.0.0.1:5173` and select **Become a donor** or **I need blood**. To explore the preloaded records, choose **Explore demo** in the footer. Switch between **Donor**, **Patient or family**, and **Hospital preview** within the demo. The dashboard displays **Service connected** once it reaches the API.

Keep your existing environment files on an existing setup. If you change the frontend origin, update `RIPPLE_CORS_ORIGINS` in `backend/.env`. If you change the backend address, update `VITE_API_BASE_URL` in `frontend/.env.local`. Restart the affected server after changes.

The Phase 02 demo keeps its workflow records in browser memory until you reload. The FastAPI health check is live. Login and registration are previews, and hospital actions operate on fictional records. Keep the demo bound to localhost and use fictional data. Supabase credentials and an LLM API key are unnecessary for this phase.

## Run the checks

```powershell
Push-Location backend
try { .venv/Scripts/python.exe -m pytest } finally { Pop-Location }
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run typecheck
npm.cmd --prefix frontend run build
```

See [the Phase 02 report](docs/phase-02-report.md) and [the implementation plan](docs/implementation-plan.md).
