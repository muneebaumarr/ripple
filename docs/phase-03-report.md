# Phase 03 completion report

## Baseline and implementation

The local `feature/app` branch, `develop`, and both fetched remote refs shared commit `67daced` before the work began. No synchronization merge was needed. The fetched refs and the baseline tree contained the existing [database contract draft](database-contract-draft.md) and no separate database teammate branch, newer schema, or Supabase migrations to review. Database-owned files were left untouched.

The existing in-memory store now commits detached snapshots across scoped requests, units, donor profiles, outreach plans, invitations, donations, utilization records, audit events and command receipts. A lock serializes commands and failed assertions roll back the complete operation. POST mutations require an idempotency key. Replay is scoped by authenticated actor, membership, method and resource path, and mismatched bodies return a conflict. Unique unit, invitation, appointment and trace checks also apply to commands with distinct keys.

The FastAPI workflow service owns scope and transitions. Patients can access only their requests, donors can access only their profiles and invitations, and staff can access assigned hospital records. Suitability confirmation, final eligibility, collection, and verified use are qualified staff actions. Audit records are separately accessible to an authorized administrator. Stock use and donor impact use unit-level facts. A request stays verified while only partly fulfilled and becomes fulfilled after the requested number of units has been confirmed used.

The patient, donor and hospital screens use the typed API client with server-scoped queries. The approved photos, tokens, branding and screen structure were retained. Controls were added within the existing sections for quantity, stock, explicit outreach approval and delivery, the two fictional donors, appointment time, staff eligibility and trace code. Login and account registration remain previews. No browser-side workflow mutations or mock inventory lists remain.

## Implemented endpoints

All paths use `/api/v1`. Request and response schemas are also exposed through the local FastAPI OpenAPI documentation.

| Area | Endpoints |
| --- | --- |
| Service and hospitals | `GET /health`, `GET /hospitals` |
| Donor preferences | `GET /me/donor-profile`, `PUT /me/donor-profile`, `PUT /me/availability`, `PUT /me/outreach-consent`, `PUT /me/preliminary-eligibility` |
| Requests | `GET /requests`, `POST /requests`, `GET /requests/{id}`, `POST /requests/{id}/verification`, `POST /requests/{id}/cancel` |
| Stock | `GET /inventory`, `POST /requests/{id}/inventory-check` with reserve, release or unavailable |
| Candidate review and outreach | `GET /requests/{id}/candidates`, `POST /requests/{id}/plans`, `POST /plans/{id}/decision`, `POST /plans/{id}/dispatch` |
| Notifications | `GET /me/notifications`, `GET /me/invitations`, `POST /invitations/{id}/response`, `POST /invitations/{id}/close` |
| Appointments and staff screening | `POST /invitations/{id}/appointment`, `POST /invitations/{id}/eligibility` |
| Collection, verified use and gratitude | `POST /requests/{id}/donations`, `POST /requests/{id}/utilization`, `GET /me/donations`, `GET /me/impact`, `POST /requests/{id}/gratitude` |
| Audit | `GET /audit-events` |

Requests accept quantity from 1 to 20, urgency, hospital ID, component and a normalized blood group. Staff responses include allocated units and current outreach state. Patient responses include allocated and used counts and gratitude availability. Donor notifications and impact omit patient identifiers and contact details. Lists expose UUID cursor pagination and the error envelope includes a correlation ID.

## Matching and approval

Shortlisting uses declared availability, opt-in consent, willingness to complete screening, membership in the hospital's synthetic area, and a component-specific group filter. Ranking prefers an exact group, then sorts by stable donor ID. The screening filter uses red cell ABO and Rh direction, plasma reverse ABO direction, and a deliberately conservative exact group rule for demo platelets. This is a shortlist policy for fictional data. Qualified staff are responsible for donor assessment and suitability, including any facility-specific component selection or testing. [Lifeblood component compatibility](https://www.lifeblood.com.au/health-professionals/products/component-compatibility)

The hospital reviews an identified candidate, approves that specific plan and separately dispatches the in-app notification. Dispatch rechecks the shortage, consent, eligibility readiness and candidate availability. Declining closes that invitation for reuse and excludes the candidate from future proposals on the same request. Staff approve the next invitation independently. Collection records a unique traced unit, and only the later staff use confirmation generates donor impact.

## Contract differences and follow-up

- The database draft assumes one unit and one utilization per request. Phase 03 supports multiple allocations and unit-level utilization with an aggregate fulfillment count. Each invitation and collection still corresponds to one donation unit. Persist uniqueness per unit, per invitation and per trace code within a hospital.
- The draft describes a delivery outbox and receipt. Local in-app delivery is one persisted invitation exposed through the notification endpoint. A separate outbox is needed for external delivery or integrations outside the local process.
- Apt scheduling, availability, preliminary screening readiness, urgency and quantity extend the original HTTP and storage drafts. Patient and staff projections differ intentionally. A single transactional unit of work must span allocation, invitation, collection, utilization, audit and idempotency records in the eventual Supabase adapter. Replace in-memory predicate scans with scoped database queries before attaching persistent storage.
- The demo only starts in explicit development mode with loopback peers and hostnames. It runs with proxy headers disabled. The frontend demo must be enabled separately on localhost. Hosted mode defaults to demo identity off, and protected endpoints fail closed until a real server-side identity resolver is configured. Demo data survives a browser refresh and resets on backend restart. Run one backend worker locally.
- Appointment scheduling records an explicit time and prevents equal-time duplicate donor appointments. It does not manage room calendars or time-slot capacity. A reschedule clears any previous eligibility decision. Impact describes collection and verified use only.

## Verification

| Check | Result |
| --- | --- |
| Git baseline | Fetched `origin`; verified `feature/app` and `develop` matched before editing. |
| Backend pytest | 21 passed, including role isolation, compatibility rules, invalid transitions, concurrent stock reservation, idempotency, both workflows and redacted projections. Two existing dependency deprecation warnings. |
| Python dependency check | Passed. |
| Frontend Vitest | 19 passed, including form validation, routes, error handling, cursor traversal and mutation headers. |
| TypeScript and Vite production build | Passed. The Windows sandbox used Vite's runner config loader. |
| Chrome Scenario A | Created a two-unit request in the patient view, verified and reserved both stock units, observed partial and then full fulfillment, and confirmed no donor invitation. |
| Chrome Scenario B | Recorded a shortage, reviewed and approved the first invitation, declined as Amina, reviewed and newly approved Bilal, accepted as Bilal, scheduled an appointment, verified eligibility and collection, then confirmed use and checked impact and anonymous gratitude. |

The browser tests used the actual production frontend build on localhost and a separately running FastAPI instance. Browser scratch files and profiles are under the ignored `backend/.local/` directory.

## Requirements for Phase 04

Use the existing scoped candidate search, proposal creation, approval, and dispatch as separate operations. Add a provider-independent LLM tool interface and actual provider tool calling only after approval. The model can propose an eligible candidate using minimal, pseudonymous context. Keep staff approval, dispatch validation, and all qualification and verification actions in deterministic application code. Preserve scoped identities, audit events, replay protection and the approved UI. Phase 03 is uncommitted on `feature/app`.
