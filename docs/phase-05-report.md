# Phase 05 completion report

## Delivery

Phase 05 was implemented on `feature/app`, which contained the latest fetched `origin/develop` commit `1fb0a1d` at the start. The branch also contained the approved Phase 04 commit `7318ce5`. No synchronization merge was needed. The approved photography, logos, typography, palette and coordinator were preserved. The Groq adapter and teammate-owned database files were untouched.

- **Donation journey.** Donors see acceptance, appointment scheduling, verified collection, component allocation and verified use only when supported by stored records. Allocation and collection are written atomically and share a timestamp. Appointments show the current booked time. The donor view refreshes every five seconds and announces verified utilization in its impact feed.
- **Anonymous gratitude.** The request owner can voluntarily choose a curated template once per verified donor utilization. Requests enter a hospital moderation queue. Only approved text is visible to the associated donor. Templates exclude recipient identity, medical details and outcome claims. Rejected messages stay private. There is no direct messaging.
- **Recognition and certificates.** The private recognition view honors the donor's existing preferences. A certificate is derived from verified collection, with the donor name as recorded at collection, the donation date, a stable donation-based reference, and the collection verification status. Donors can view it, download standalone HTML or open the print view. The certificate is issued by Ripple and makes no claim of hospital endorsement or a patient outcome.
- **Community impact.** The aggregate endpoint counts registered donors, verified donations, fulfilled requests and verified component utilization from the repositories. The demo clearly marks fictional records. Stock utilization counts toward community utilization without generating donor impact.

## API and database handoff

| Interface | Contract |
| --- | --- |
| `GET /api/v1/me/journeys` | Donor-scoped paginated invitation journeys, with recorded milestones and the certificate projection when eligible. |
| `GET /api/v1/community/impact` | Authenticated aggregate totals and the fictional demo flag. No personal information. |
| `POST /api/v1/requests/{id}/gratitude` | Request owner submits an allowlisted template after verified donor use. Existing idempotency rules apply. |
| `GET /api/v1/gratitude/pending` | Hospital-scoped paginated pending templates. The response excludes donor and recipient identifiers. |
| `POST /api/v1/gratitude/{id}/moderation` | Assigned hospital staff approve or reject a pending message. A terminal decision cannot be overwritten by another key. |
| `GET /api/v1/me/impact` | Donor-only verified utilization feed. Message text is included only after hospital approval. |

**For the database teammate:** Preserve the existing records and transaction boundaries. This is an application contract for Phase 06 review. No migration was applied.

| Record | Required change |
| --- | --- |
| Invitation | Add nullable UTC `accepted_at` and `appointment_scheduled_at`. Set them only on accepted responses and successful schedules. The latest schedule timestamp pairs with the stored appointment. |
| Donation | Add a private `donor_name` snapshot at verified collection. The certificate is a read-only projection of the unique donation record. No certificate table or public verification endpoint is required. |
| Gratitude | Add one row per utilization with a unique utilization foreign key, allowlisted `template_id`, `submitted_at`, `status` of pending, approved or rejected, and nullable `reviewed_by` and `reviewed_at`. Derive patient and hospital scope through utilization and request. Derive donor scope through the associated component and donation. |
| Audit and compatibility | Store submission and moderation audit events in the same transaction. Legacy unmoderated utilization template values must remain hidden until reviewed or migrated. Do not invent acceptance timestamps or certificate names for older rows. |

Use application authorization and corresponding row policies for certificate data, moderation and gratitude reads. Retain one-shot moderation and request idempotency at the persistence boundary. Utilization itself is the notification source. A future unread state or out-of-app delivery can be added independently.

## Verification

- Backend pytest: 42 passed, including privacy, pending/approved/rejected gratitude, duplicate moderation, stable certificates, real aggregate counts and no premature utilization. Python dependency check passed. Existing dependency deprecation warnings remain.
- Frontend Vitest: 20 passed. TypeScript and the production build passed. The certificate test verifies the HTML escapes donor-controlled text.
- Chrome exercised invitation acceptance, scheduling, eligibility, collection, utilization, pending gratitude, hospital approval and donor receipt using the production frontend and the same local FastAPI records across browser sessions. The donor saw the verified use notification, could download the certificate, and could open its printable view with a regular click. The mobile donor and patient views had no horizontal overflow. The test did not send a print job.

## Screenshots

- [Desktop donor journey and verified impact](phase-05-screenshots/donor-impact-desktop.jpg)
- [Desktop hospital moderation queue](phase-05-screenshots/moderation-desktop.jpg)
- [Mobile appreciation certificate](phase-05-screenshots/certificate-mobile.jpg)
- [Mobile patient gratitude status](phase-05-screenshots/gratitude-mobile.jpg)

## Remaining limitations

The in-memory demo resets on backend restart. Notifications are in-app and have no unread acknowledgement. The downloadable certificate is printable HTML and is private until the donor chooses to share it. Legacy rows without the new timestamp or name snapshot omit unsupported facts. The database contract above is ready for teammate review in the repository. No separate message was sent. No commit, push or Phase 06 work was performed.
