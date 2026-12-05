# Ripple architecture

Use a modular monolith with React, Vite, TypeScript, Tailwind CSS and Lucide React in `frontend/`. Put FastAPI, Pydantic and pytest in `backend/`. Use Supabase PostgreSQL and Auth after integration. Vercel and Render are the intended frontend and backend deployment targets.

| Proposed path | Responsibility |
| --- | --- |
| `frontend/src/features/` | Landing, patient request, hospital queue and request detail, donor invitations and impact, admin audit. |
| `frontend/src/lib/api/` | Typed HTTP calls and normalized errors. |
| `backend/app/api/v1/` | Request and response schemas, actor binding and route dispatch. |
| `backend/app/{requests,inventory,coordination,impact}/` | Domain records and command services. Requests owns verification and lifecycle. Inventory owns reservations, collection and utilization facts. Coordination owns plans, invitations and delivery. Impact owns donor views and gratitude. |
| `backend/app/ports/` | Repository interfaces, transaction boundary, identity, planner and notification ports. |
| `backend/app/adapters/` | In-memory repositories and synthetic fixtures, local demo identities, scripted planner and simulated notifications. |
| `backend/tests/` | Domain and HTTP integration tests with isolated fixtures. |

API adapters call services. Services enforce transitions and authorization and depend on ports. The application composition root supplies adapters. Demo identities are server-resolved fixtures enabled explicitly for localhost use. Frontend role selection identifies a fixture in this mode. Hosted mode requires server-verified identity and server-derived roles and memberships.

## Workflow

- Request begins `submitted`. Assigned hospital staff record `verified` or terminal `rejected`. The request becomes `fulfilled` only when staff verify utilization. Owner or assigned staff can cancel before collection or stock utilization. Cancellation atomically releases reserved stock, closes pending invitations and invalidates unsent work. After collection, only use verification is supported in the MVP.
- Inventory outcome starts `unchecked`. Assigned staff either confirm suitability and reserve an available unit, yielding `reserved`, or record `unavailable`. Reservations are exclusive. A stock reservation closes pending outreach and prevents new outreach. The unit moves from `available` to `reserved`, then `used`. Cancellation releases it to `available`.
- A verified request with `unavailable` inventory can receive a `pending_approval` plan for one opted-in donor. Staff approve or reject it. Approval binds the immutable request, donor, channel and template version to the action. Dispatch rechecks request state, approval and consent, enqueues one simulated delivery, and marks the plan `dispatched`. Cancellation or loss of prerequisites invalidates pending work.
- An invitation moves from `pending` to `accepted`, `declined` or `closed`. Decline allows a new plan for an uncontacted donor. Assigned staff can close an invitation if eligibility fails or the donor withdraws. A closed invitation cannot support collection.
- Assigned qualified staff record an eligibility decision for an accepted invitation. A positive current decision plus staff confirmation allows a single collection and creates a traced unit reserved to the request. Assigned staff later confirm that unit's use in a separate command. Donor impact is a projection of that utilization event. Patient gratitude is optional and uses approved templates without identity or free text.

## Agent boundary

The implemented [Phase 04 coordinator](phase-04-report.md) uses a bounded native tool loop, a repository-backed action history and exact, expiring hospital approvals. Applying an approval invokes the existing staff-authorized domain operation within the same transaction that consumes the approval.

The planner accepts a verified, inventory-cleared request reference and consent-filtered, pseudonymous candidate references with availability. It proposes one candidate and a permitted template through typed tools. The orchestration service validates the proposal and stores it for approval. The planner has read-only context and proposal capabilities. Staff commands own approval, dispatch, eligibility, suitability, collection and use. Simulated delivery consumes a unique outbox record and writes a receipt using the same delivery key. The final hackathon implementation must use an actual LLM tool-calling adapter through a provider-independent interface. A scripted adapter is for local development and automated tests only.
