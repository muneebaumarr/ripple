# Deploy Ripple for the hackathon

Ripple is a hackathon demonstration with fictional records. Use the existing dedicated Supabase project and confirmed demo accounts.

## 1. Publish the approved source

Use GitHub repository `muneebaumarr/ripple` and branch `feature/app`. Verify that GitHub shows the exact release commit containing the public donor search, demonstration notice, and `frontend/vercel.json`. Hosting providers cannot read uncommitted local files.

## 2. Create the Vercel project

1. In Vercel, choose **Add New → Project** and import `muneebaumarr/ripple`. Select **Vite** and set the root directory to `frontend`.
2. Use Node.js **24.x**, install `npm ci`, build `npm run build`, and publish `dist`. A static frontend has no start command. The repository's `frontend/vercel.json` supplies the build settings and rewrites deep links such as `/login` and `/find-blood` to `/index.html`.
3. Set the **Production Branch** to `feature/app`. If Vercel first builds a preview while the project is being created, select the production branch and redeploy after completing the variables below. Copy the stable production HTTPS origin from **Settings → Domains**.

[Vercel Vite setup](https://vercel.com/docs/frameworks/frontend/vite) · [Vercel Node.js versions](https://vercel.com/docs/functions/runtimes/node-js/node-js-versions)

## 3. Deploy FastAPI as a second Vercel project

1. In Vercel, choose **Add New → Project** again and import the same repository. Give this project a distinct name such as `ripple-api`. Set **Production Branch** to `feature/app`, **Root Directory** to `backend`, and **Framework Preset** to **FastAPI**.
2. Leave **Install Command**, **Build Command**, and **Output Directory** at the framework defaults. Vercel installs `backend/requirements.txt` and packages the ASGI application at `app.main:app`. No custom start command or Uvicorn process is needed. The backend's `.python-version` selects Python **3.13**, and `backend/vercel.json` sets a **120-second** function duration. Keep Fluid Compute enabled.
3. Add the variables below to the backend project's **Production** environment. Copy the restricted login's URI from the ignored local file `backend/.local/hosted-runtime.env`.
4. Deploy and copy the backend's stable production HTTPS origin. Open `/api/v1/health` for liveness and `/api/v1/ready` for database and configuration readiness. Both should return HTTP 200 with `{"status":"ok","service":"ripple"}`. These are application checks. There is no separate health-check path setting for this Vercel Function.

| Backend Vercel variable | Value |
| --- | --- |
| `RIPPLE_ENVIRONMENT` | `production` |
| `RIPPLE_DEMO_MODE` | `false` |
| `RIPPLE_FICTIONAL_RECORDS` | `true` |
| `RIPPLE_CORS_ORIGINS` | `["https://<production-frontend>.vercel.app"]`, substituting the exact production origin without a trailing slash |
| `RIPPLE_SUPABASE_URL` | Existing Supabase project HTTPS URL |
| `RIPPLE_SUPABASE_PUBLISHABLE_KEY` | Existing project publishable key |
| `RIPPLE_DATABASE_URL` | Restricted `ripple_backend` Session pooler URI with TLS, from the ignored runtime file |
| `RIPPLE_AGENT_PROVIDER` | `openai_compatible` |
| `RIPPLE_AGENT_BASE_URL` | `https://api.groq.com/openai/v1` |
| `RIPPLE_AGENT_MODEL` | `openai/gpt-oss-120b` |
| `RIPPLE_AGENT_API_KEY` | Existing Groq API key, stored only on the backend |
| `RIPPLE_AGENT_TIMEOUT_SECONDS` | `60` |

The migrations and demo seed are already applied to the verified Supabase project. The existing restricted TLS Session pooler URI uses port 5432. Each repository operation opens a short connection and closes it at the transaction boundary. Prepared statements are disabled, and PostgreSQL provides the shared state for all invocations. Keep the database owner URI and Supabase secret key out of both projects. If the frontend hostname changes, update the exact CORS origin and redeploy the backend. [Vercel FastAPI setup](https://vercel.com/docs/frameworks/backend/fastapi) · [Python runtime](https://vercel.com/docs/functions/runtimes/python) · [Function duration](https://vercel.com/docs/functions/configuring-functions/duration)

## 4. Finish the frontend and Supabase Auth settings

1. In Vercel **Settings → Environment Variables**, add these values to **Production**, then deploy the latest release commit again.

   | Vercel variable | Value |
   | --- | --- |
   | `VITE_API_BASE_URL` | `https://<backend-project>.vercel.app/api/v1` |
   | `VITE_RIPPLE_DEMO` | `false` |
   | `VITE_SUPABASE_URL` | Same public Supabase project HTTPS URL |
   | `VITE_SUPABASE_PUBLISHABLE_KEY` | Same project publishable key |

2. In Supabase **Authentication → URL Configuration**, set **Site URL** to the Vercel production origin and allow the exact `https://<production-frontend>.vercel.app/login` redirect. Keep email/password authentication and email confirmation enabled. The existing seeded demo users are already confirmed. [Supabase redirect URLs](https://supabase.com/docs/guides/auth/redirect-urls)
3. Open the public frontend. Refresh `/login` and `/find-blood` directly to check routing. Check the footer notice and verify that `/find-blood` identifies volunteer profiles and responses as fictional. Share passwords privately with judges.

## 5. Public verification

Record the exact deployed HTTPS URLs and release commit in the README after the checks pass.

- At the backend Vercel URL, check health, readiness, and the exact frontend CORS origin. Use `/api/v1/ready` to detect missing database or CORS configuration. Inspect Vercel function logs for status and correlation IDs.
- Use separate browser profiles for the seeded patient, hospital, and donors. Sign in through the general `/login` route. Confirm role-specific routes and restored sessions after reload. Confirm that an unsigned user cannot open the hospital dashboard.
- As the patient, create a fictional O+ red cell request at Cedar Community Hospital. As hospital staff, verify it and check inventory. For a clean shortage demo, request more units than are available. Inspect the coordinator's actual tool results.
- Verify that no invitation is sent before hospital approval. Approve the first invitation, decline it in the first donor's account, and observe that the coordinator replans. Approve the alternative invitation, accept in the alternative donor's account and approve the proposed appointment.
- As hospital staff, verify the fictional screening, collection and component utilization. As the second donor, verify the impact timeline updates only after utilization is confirmed. Confirm that the rejected donor cannot see that impact.
- While a fictional approval is pending, redeploy the same backend commit. Confirm that the next invocation reads the same approval and tool history. After staff approval, advance the run and confirm that the consumed approval cannot be replayed.

## Technical notes

The React frontend authenticates through Supabase Auth. FastAPI validates the access token and resolves role and hospital membership from PostgreSQL. The coordinator invokes native Groq tools, applies deterministic compatibility and consent checks, and persists execution records and approval gates in the existing repositories. PostgreSQL transactions protect inventory, approval consumption, and audit writes. The runtime login has restricted grants and no owner privileges. The volunteer search is a separate presentation using simulated profiles and responses with no actual outreach.

Each coordinator advance is a bounded request. PostgreSQL holds run state, leases, tool results, and approvals between requests. A pending approval or donor response ends the invocation. Staff resume through the dashboard, and a later invocation can recover an expired execution lease.

Phase 06 verified the hosted database and live Groq with a local FastAPI process. Verification on the two public Vercel projects is pending.

Release preflight passed 54 backend tests, 22 frontend tests, TypeScript, and the Vite production build. A local FastAPI instance running production settings passed readiness with the restricted Supabase login, accepted a confirmed fictional patient session, denied patient inventory access, and rejected a localhost demo token. The public service URLs remain unverified.
