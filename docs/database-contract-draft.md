# Database contract draft

Historical Phase 00 proposal for the process-local adapter. The [Phase 06 report](phase-06-report.md) and [versioned migration](../supabase/migrations/202612050001_ripple.sql) define the implemented PostgreSQL contract and deployment procedure.

| Record | Required identifiers and facts |
| --- | --- |
| Actor and HospitalMembership | Actor id, role, hospital id and qualified-staff permission where applicable. |
| DonorProfile | Actor id, outreach opt-in, availability and synthetic candidate reference. |
| BloodRequest | Id, patient owner id, assigned hospital id, component, blood group label, status, inventory outcome and timestamps. |
| ComponentUnit | Id, hospital id, unique trace code within the hospital, optional donation id, component, state and nullable reservation request id. |
| OutreachPlan | Id, request id, donor id, channel, template id/version, state, approval actor and timestamp. Approved content is immutable. |
| Invitation and Delivery | Invitation id, plan id, request id, donor id and response state. Delivery has a unique invitation id, delivery key, outbox status and receipt. |
| Eligibility | Invitation id, decision, qualified verifier id and recorded_at. Store decision and provenance, with clinical details held by the hospital. |
| Donation | Id, request id, accepted invitation id, hospital id, verifier id and verified_at. |
| Utilization | Id, request id, component unit id, verifier id and verified_at. |
| Gratitude | Id, utilization id, patient owner id, approved template id and created_at. |
| AuditEvent and CommandReceipt | Event id, actor id, action, resource ref, outcome and time. Receipt records scoped key, request digest and original result. |

Repositories provide scoped loads, bounded lists and saves for these aggregates. A transaction port covers state comparison, audit, outbox and command receipts. In-memory transactions serialize command mutations and commit the full write set together. The eventual database adapter must provide equivalent race and rollback behavior. Use database uniqueness or equivalent transactional constraints for:

- One active reservation per unit and one per request.
- One active outreach attempt per request and one invitation per request and donor. One delivery per invitation.
- One verified donation per invitation and request. One traced unit per donation for the MVP.
- One utilization per unit and request. One gratitude per utilization.
- One receipt per idempotency scope and key.

The request, unit, membership and verifier must refer to the same hospital for staff commands. Actor scope is enforced in application services and backed by database access controls upon integration. Public clients receive explicit response projections. Keep contact data out of planner inputs, audit payloads and gratitude. Store timestamps in UTC and persist an audit event for accepted verification, consent, approval, collection and use mutations.

Before Phase 06, agree identity and membership mapping, table and enum names, trace conventions, transaction strategy, access policy tests, retention and any differences from the logical record model. Confirm whether projected demo states require migration if durable pilot data ever exists.
