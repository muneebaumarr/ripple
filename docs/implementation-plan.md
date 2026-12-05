# Implementation plan

Treat 13 hours as a planning budget for one synthetic end-to-end demo. Phase 00 is the contract deliverable. Times are estimates. Review each phase's results before beginning the next.

| Phase | Budget | Work and exit check |
| --- | ---: | --- |
| 00 Architecture and contracts | 1.0 h | Review eight documents, scope and environment. Await Phase 01 approval. |
| 01 Foundation | 1.25 h | Establish frontend, backend, env examples and test entry points on the app branch. Verify a clean install, frontend build and API health response. Confirm runtime versions against dependencies. |
| 02 Website and interfaces | 2.0 h | Build one reachable view per role and connect controls to the typed API boundary. Check keyboard use and narrow and wide layouts. |
| 03 Core backend | 3.0 h | Implement scoped requests, staff verification, inventory and atomic transitions with in-memory fixtures. Test stock fulfillment and authorization. |
| 04 Coordination | 2.0 h | Implement the provider-independent tool-calling interface with a real LLM adapter, consent filtering, agent proposal, approval, simulated dispatch and decline retry. Exercise actual tool calling for the final hackathon demo and use a scripted adapter for development and automated tests. Test denial before approval and deduplication. |
| 05 Verified impact | 1.75 h | Implement eligibility, collection, traceable use, donor impact and template gratitude. Test separation and access. |
| 06 Integration and testing | 1.0 h | Run both demo journeys and review the Supabase draft with the teammate. Schedule actual adapter integration against the agreed schema when available. |
| 07 Deployment and submission | 1.0 h | Rehearse with fictional fixtures and prepare local demo instructions and submission. Hosted deployment depends on integrated identity and persistence. |
| Total | 13.0 h | Synthetic end-to-end MVP. |

## Release checks for the demo

1. Staff verify a request and reserve a stock unit. Concurrent attempts cannot reserve the same unit. Utilization completes the request and creates zero outreach or donor impact for the seeded stock scenario.
2. With stock unavailable, staff preview one candidate, approve and dispatch. Approval bypass, repeated delivery and dispatch after cancellation or consent withdrawal fail safely. A donor decline triggers a fresh proposal for a different eligible-for-outreach candidate, with its own approval.
3. A second donor accepts. Staff record positive eligibility and verify collection. Impact stays empty until the separate utilization command is accepted. A duplicate donation or use attempt cannot create a second record. The owner sends a template gratitude message and the donor sees it without recipient identity.
4. Try cross-hospital access, another patient's request, another donor's invitation, incomplete inputs and repeated commands with changed data. Verify status codes and unchanged persisted state after failures.
5. Run pytest, the frontend type check and production build, then rehearse both journeys through the web UI. Restart behavior should reset fixtures by design.
