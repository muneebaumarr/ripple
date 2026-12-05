# Ripple product requirements

## Problem Statement

Patients and families need a clear way to ask for blood and see what a hospital has verified. Donors need control over whether they participate and credible feedback about their contribution. Hospitals need to check inventory and coordinate outreach without exposing private information or delegating clinical decisions. These needs come from the hackathon brief and are product assumptions for the demo.

## Solution

Build a responsive website for the SOFTCOM’27 GIKI Hackathon under Agentic AI for Humanity. The synthetic demo follows one patient request through hospital verification, an inventory check, approved donor outreach, a donor response, and separately verified collection and component use. The donor can see verified impact and receive optional anonymous gratitude. A second prepared scenario shows inventory fulfillment without outreach.

The 13-hour MVP uses localhost demo identities, in-memory storage, simulated delivery, and one component and unit per request. Demonstrate decline and substitution with two fictional donors. The final hackathon implementation must use actual LLM tool calling through a provider-independent interface. Use a scripted planner only for development and automated tests. Live delivery, public accounts, durable storage, multiple units per request and recognition or service records are follow-up scope.

## User Stories

| Role | Need | Acceptance criteria |
| --- | --- | --- |
| Patient or family | Submit a request and follow progress | An owner can submit and read their request. Another patient cannot read it. Gratitude opens only after verified use of a donation linked to their request. |
| Hospital or blood bank | Verify demand and use available inventory first | Assigned staff can verify or reject a request. Staff confirm suitability and may reserve stock. A verified request with unavailable suitable stock can enter approved outreach. |
| Hospital or blood bank | Coordinate a donation and verify impact | Staff approve a specific plan, record eligibility, verify collection, then separately verify use of a traced component unit. Duplicate or invalid steps leave state unchanged. |
| Donor | Choose whether to participate | An opted-in donor can accept or decline their own simulated invitation. A decline allows a new plan requiring fresh approval. Donors see impact only after use is verified. |
| Administrator | Inspect workflow exceptions | Admin can view redacted audit events and demo delivery state. Hospital permissions require a hospital membership. |

## Implementation Decisions

Use the module boundaries in [architecture](architecture.md), the [HTTP contract](api-contract.md), and the proposed [persistence contract](database-contract-draft.md). Optimize the demo for two outcomes that judges can observe. Stock fulfillment sends zero invitations, and one verified donor contribution yields one impact entry. Keep language factual and optional throughout. Critical tests and the time budget are in the [implementation plan](implementation-plan.md). Real deployment depends on the database and identity agreement.
