# Phase 01 completion report

## Implementation

Phase 01 work is on `feature/app`. The backend provides an application factory, validated environment settings, local CORS, a typed `GET /api/v1/health` endpoint and a consistent JSON error envelope with a correlation ID. Typed repository ports cover requests and inventory. The in-memory store supports scoped reads and atomically publishes successful writes across both repositories. Each app instance has its own store.

The frontend uses React, Vite, TypeScript, Tailwind CSS, React Router and Lucide React. It includes public and dashboard layouts, the approved color tokens, self-hosted Plus Jakarta Sans, and reusable Button, Card, Input, Badge, Navbar and Footer components. Landing, login, registration, donor, patient and hospital routes are available. The role previews use the typed API client to show service availability and let the user retry a failed connection. The landing uses a simple brand illustration for the foundation. Human photography can be incorporated in the Phase 02 website work.

The [README](../README.md) gives the Windows PowerShell setup, startup and test commands. Local environment examples contain only loopback configuration. The existing ignore rules cover local environment files, the virtual environment, installed frontend dependencies and build output.

## Versions verified on Windows

| Area | Installed versions |
| --- | --- |
| Runtimes | Python 3.15.2, Node.js 26.13.1, npm 12.2.3 |
| Backend | FastAPI 0.165.1, Pydantic 2.14.4, Pydantic Settings 2.16.4, Uvicorn 0.55.0 |
| Backend testing | pytest 9.2.0, HTTPX 0.29.0 |
| Frontend | React 19.3.1, React Router 7.18.7, Vite 7.3.8, TypeScript 5.9.3, Tailwind CSS 4.3.5, Lucide React 0.577.0 |
| Frontend testing and font | Vitest 4.1.12, Plus Jakarta Sans Fontsource package 5.3.0 |

The Windows launcher registered only Python 3.15.2. The isolated environment uses that interpreter. Python 3.13 remains the preferred option on machines where it is installed and was untested in this checkout.

## Verification

| Check | Result |
| --- | --- |
| Backend pytest | 7 passed. Covers health, validation and error envelopes, CORS, repository scopes and transaction rollback. |
| Python dependency check | Passed. |
| Frontend Vitest | 10 passed. Covers route rendering and typed API success and failure behavior. |
| TypeScript | Passed. |
| Production frontend build | Passed. |
| Local services | FastAPI on `127.0.0.1:8000` and Vite on `127.0.0.1:5173`. |
| Live HTTP smoke | Vite served the patient route and transformed client module. The actual frontend client reached the running API using its configured URL, and the API returned HTTP 200 with the expected CORS origin and correlation header. |

Vitest and the build passed with Vite's `--configLoader runner` option because esbuild config bundling could not read a parent directory in the Windows sandbox. Vite started with the standard dev command outside the sandbox. Browser visual verification could not complete because the computer-use tool could not identify Chrome's active URL. The live smoke test exercised the actual client module through Vite with Node.js, and visual rendering and browser behavior remain to be verified.

## Limits and remaining risks

- Account and role routes are previews. Supabase authentication and database access remain later-phase work owned with the database teammate.
- In-memory records are lost on restart and are local to one process. Request and inventory workflow endpoints, full dashboards, donor matching and agent workflows remain later-phase work.
- Phase 01 runs without Supabase or LLM credentials. The final hackathon implementation requires real LLM tool calling through a provider-independent interface. The scripted planner is reserved for development and automated tests.
- The backend suite emitted upstream deprecation warnings from FastAPI telemetry and Starlette's test-client integration. The tests and dependency check passed.
- Phase 01 is ready for review. No commit, push or merge was performed.
