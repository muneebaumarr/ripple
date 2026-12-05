# API contract draft

The [Phase 03 report](phase-03-report.md#implemented-endpoints) describes the implemented contract and extensions for quantity, partial fulfillment, candidate review and appointments. This draft records the original single-unit design.

All paths below are under `/api/v1`. Use JSON, opaque UUID identifiers, UTC timestamps and typed Pydantic enums. Demo identity maps to a server-defined fixture. Hosted identity uses a verified bearer token with server-resolved roles and hospital membership. Client payloads cannot assign roles. Validate enum values, reject unknown keys and bound list sizes. Lists use an opaque cursor and a limit from 1 to 50, default 20.

| Method and path | Actor and scope | Input → success |
| --- | --- | --- |
| GET /health | Public | — → service status |
| GET /ready | Public | — → storage and deployment readiness, or HTTP 503 |
| GET /me | Signed-in account | — → trusted application role |
| POST /blood-availability | Public | area, blood_group, component → hospitals with exact-match available stock and a fictional-data flag |
| POST /requests | Patient | hospital_id, component, blood_group_label → Request |
| GET /requests | Patient or staff | cursor, limit → owned or hospital-assigned Request summaries |
| GET /requests/{id} | Owner or assigned staff | — → Request |
| POST /requests/{id}/verification | Assigned staff | decision (verify or reject) → Request |
| POST /requests/{id}/inventory-check | Assigned staff | outcome (reserve or unavailable), unit_id if reserve → Request |
| POST /requests/{id}/cancel | Owner or assigned staff | — → Request |
| POST /requests/{id}/plans | Assigned staff | — → Plan generated through the planner port |
| POST /plans/{id}/decision | Assigned staff | decision (approve or reject) → Plan |
| POST /plans/{id}/dispatch | Assigned staff | — → Invitation with simulated delivery state |
| PUT /me/outreach-consent | Donor | opted_in → consent status |
| GET /me/invitations | Donor | cursor, limit → own Invitations |
| POST /invitations/{id}/response | Invited donor | decision (accept or decline) → Invitation |
| POST /invitations/{id}/close | Assigned staff | — → Invitation |
| POST /invitations/{id}/eligibility | Assigned qualified staff | decision (eligible or ineligible) → staff-only Eligibility |
| POST /requests/{id}/donations | Assigned qualified staff | invitation_id, trace_code → Donation plus unit_id |
| POST /requests/{id}/utilization | Assigned qualified staff | unit_id → Utilization |
| GET /me/impact | Donor | cursor, limit → own Impact entries |
| POST /requests/{id}/gratitude | Patient owner | template_id → Gratitude receipt |
| GET /audit-events | Admin | cursor, limit → redacted audit summaries |

Component labels for the initial synthetic dataset are `red_cells`, `platelets`, and `plasma`. Blood group labels are controlled demo fixture values. Hospital confirmation is required for every suitability decision. A request represents one unit. Staff inventory choices are exposed in assigned Request detail as a bounded list of available hospital units with identifiers and labels. The list describes stock and carries no clinical recommendation.

## Response projections

- Request includes id, component, blood_group_label, hospital_id, status, inventory outcome and timestamps. Staff detail adds reserved_unit_id where applicable and the current Plan, Invitation, Eligibility and Donation references needed to advance the workflow. Patient view includes a gratitude availability flag and omits internal coordination details.
- Plan includes id, request_id, candidate reference, template identifier and version, status and timestamps. Invitation includes id, hospital display name, component, status and delivery status. Staff see request and candidate references. Donors see no patient identifier or contact data.
- Eligibility includes id, invitation_id, decision and recorded_at. Donation includes id, request_id, unit_id and verified_at. Utilization includes id, request_id, unit_id and verified_at.
- Impact includes utilization reference, component, verified_at and optional approved gratitude text. Audit summaries contain action, timestamp, outcome and opaque resource reference. Lists return `items` and `next_cursor`.

Use 201 for newly created resources and 200 for reads, updates and successful replay of updates. Use 401 for missing identity, 403 for a denied role, 404 for missing or out-of-scope resources, 409 for conflicts or invalid transitions, 422 for validation errors and 503 for temporarily unavailable dependencies. Errors include `code`, safe `message` and `correlation_id`.

Require an `Idempotency-Key` on POST commands. Scope it by actor, method and concrete resource path. Recheck authorization on replay, return the original success for the same canonical body, and return 409 for the same key with a different body. Business uniqueness rules also apply across different keys. Consult [architecture](architecture.md) for transitions and the [database draft](database-contract-draft.md) for atomicity.
