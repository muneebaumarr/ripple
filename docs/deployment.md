# Deploy Ripple for the hackathon

Ripple is a hackathon demonstration with fictional records. Use the existing dedicated Supabase project and confirmed demo accounts.

## 1. Publish the approved source

Use GitHub repository `muneebaumarr/ripple` and branch `feature/app`. Verify that GitHub shows the exact release commit containing the public donor search, demonstration notice, and `frontend/vercel.json`. Hosting providers cannot read uncommitted local files.

## 2. Create the Vercel project

1. In Vercel, choose **Add New → Project** and import `muneebaumarr/ripple`. Select **Vite** and set the root directory to `frontend`.
2. Use Node.js **24.x**, install `npm ci`, build `npm run build`, and publish `dist`. A static frontend has no start command. The repository's `frontend/vercel.json` supplies the build settings and rewrites deep links such as `/login` and `/find-blood` to `/index.html`.
3. Set the **Production Branch** to `feature/app`. If Vercel first builds a preview while the project is being created, select the production branch and redeploy after completing the variables below. Copy the stable production HTTPS origin from **Settings → Domains**.

[Vercel Vite setup](https://vercel.com/docs/frameworks/frontend/vite) · [Vercel Node.js versions](https://vercel.com/docs/functions/runtimes/node-js/node-js-versions)

## 3. Deploy FastAPI to Render

1. Choose **New → Web Service** and connect the same GitHub repository. Select branch `feature/app` and root directory `backend`.
2. Set **Language** to **Python 3**. Use build command `python -m pip install -r requirements.txt` and start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Set the **Health Check Path** to `/api/v1/ready`. Use `/api/v1/health` for process liveness.
3. Add the variables below in the Render Environment tab. Copy the restricted login's URI from the ignored local file `backend/.local/hosted-runtime.env`. Keep that URI in Render's backend configuration only.
4. Deploy. Copy the Render HTTPS origin, then open its `/api/v1/health` and `/api/v1/ready` endpoints. Both should return HTTP 200 with `{"status":"ok","service":"ripple"}`.

| Render variable | Value |
| --- | --- |
| `PYTHON_VERSION` | `3.13.5` |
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

The migration and demo seed have already been applied to the verified Supabase project. Keep the database owner URI and Supabase secret key out of the deployment. If the Vercel hostname changes, update the exact CORS origin on Render. [Render FastAPI setup](https://render.com/docs/deploy-fastapi) · [Render Python versions](https://render.com/docs/python-version)

## 4. Finish the frontend and Supabase Auth settings

1. In Vercel **Settings → Environment Variables**, add these values to **Production**, then deploy the latest release commit again.

   | Vercel variable | Value |
   | --- | --- |
   | `VITE_API_BASE_URL` | `https://<backend-service>.onrender.com/api/v1` |
   | `VITE_RIPPLE_DEMO` | `false` |
   | `VITE_SUPABASE_URL` | Same public Supabase project HTTPS URL |
   | `VITE_SUPABASE_PUBLISHABLE_KEY` | Same project publishable key |

2. In Supabase **Authentication → URL Configuration**, set **Site URL** to the Vercel production origin and allow the exact `https://<production-frontend>.vercel.app/login` redirect. Keep email/password authentication and email confirmation enabled. The existing seeded demo users are already confirmed. [Supabase redirect URLs](https://supabase.com/docs/guides/auth/redirect-urls)
3. Open the public frontend. Refresh `/login` and `/find-blood` directly to check routing. Check the footer notice and verify that `/find-blood` identifies volunteer profiles and responses as fictional. Share passwords privately with judges.

## 5. Public verification

Record the exact deployed HTTPS URLs and release commit in the README after the checks pass.

- At the Render URL, check health, readiness, and the exact Vercel CORS origin. Use `/api/v1/ready` for a missing database or CORS configuration; inspect Render logs for safe status and correlation IDs.
- Use separate browser profiles for the seeded patient, hospital, and donors. Sign in through the general `/login` route. Confirm role-specific routes and restored sessions after reload. Confirm that an unsigned user cannot open the hospital dashboard.
- As the patient, create a fictional O+ red cell request at Cedar Community Hospital. As hospital staff, verify it and check inventory. For a clean shortage demo, request more units than are available. Inspect the coordinator's actual tool results.
- Verify that no invitation is sent before hospital approval. Approve the first invitation, decline it in the first donor's account, and observe that the coordinator replans. Approve the alternative invitation, accept in the alternative donor's account and approve the proposed appointment.
- As hospital staff, verify the fictional screening, collection and component utilization. As the second donor, verify the impact timeline updates only after utilization is confirmed. Confirm that the rejected donor cannot see that impact.
- If verifying persistence across a service restart, restart while a fictional approval is pending and confirm the same approval and tool history survive. Check that the consumed approval cannot be replayed.

## Technical notes

The React frontend authenticates through Supabase Auth. FastAPI validates the access token and resolves role and hospital membership from PostgreSQL. The coordinator invokes native Groq tools, applies deterministic compatibility and consent checks, and persists execution records and approval gates in the existing repositories. PostgreSQL transactions protect inventory, approval consumption, and audit writes. The runtime login has restricted grants and no owner privileges. The volunteer search is a separate presentation using simulated profiles and responses with no actual outreach.

Phase 06 verified the hosted database and live Groq with a local FastAPI process. Public Render and Vercel deployment status is pending until the deployment URLs and the checks above are available.

Release preflight passed 54 backend tests, 22 frontend tests, TypeScript, and the Vite production build. A local FastAPI instance running production settings passed readiness with the restricted Supabase login, accepted a confirmed fictional patient session, denied patient inventory access, and rejected a localhost demo token. The public service URLs remain unverified.
