# Phase 04 completion report

## Status

The coordinator implementation is on `feature/app`. Approved photography, branding, typography, palette and page layouts were preserved. The hospital view adds one coordinator panel using existing Ripple components. No Supabase migrations, teammate-owned files, or Phase 05 implementation were changed.

**Both live Groq browser scenarios passed on December 5, 2026.** The backend used `openai/gpt-oss-120b` through Groq's OpenAI-compatible Chat Completions endpoint. A corrected backend credential resolved the earlier HTTP 401. The scripted rehearsal remains separate evidence.

## Architecture and state

The provider interface accepts a goal, minimal request context, structured tool definitions, and prior native tool call results. The OpenAI-compatible adapter sends Chat Completions function definitions and uses only the returned native function call. It feeds sanitized execution results back as tool messages. Backend code validates the tool name, JSON schema and domain preconditions before opening a mutation. Free-form model content is discarded. The repository records concise explanations generated from local actions, structured results and responses, approvals and audit events. [Native function calling guide](https://developers.openai.com/api/docs/guides/function-calling) · [Chat Completions reference](https://developers.openai.com/api/reference/resources/chat)

A run is keyed by request ID and backed by the existing transactional repository interface. It survives browser reloads and can pause across HTTP requests. A lease prevents concurrent advances, and provider calls occur outside repository transactions. Staff can resume from a pause. The panel polls for actual donor response changes and displays the resulting replanning event. A staff member presses **Resume coordination** to advance again. The in-memory adapter loses records when the API restarts. A future durable adapter will need transactional lease, approval consumption and history support.

## Provider configuration

Set these values in the backend environment or its ignored local `.env`. The frontend receives neither the key nor the base URL of the LLM provider.

| Variable | Purpose |
| --- | --- |
| `RIPPLE_AGENT_PROVIDER` | `disabled` by default. Use `openai_compatible` for a real provider, or `scripted` for a local development rehearsal. |
| `RIPPLE_AGENT_MODEL` | Native tool-capable model identifier supported by the configured provider. |
| `RIPPLE_AGENT_API_KEY` | Provider key, loaded server-side as a secret. |
| `RIPPLE_AGENT_BASE_URL` | API root including its path prefix, default `https://api.openai.com/v1`. The adapter appends `/chat/completions`. |
| `RIPPLE_AGENT_TIMEOUT_SECONDS` | Whole-advance time budget, default 30 seconds. |
| `RIPPLE_AGENT_TURN_LIMIT`, `RIPPLE_AGENT_RUN_LIMIT` | Default 10 tool turns per advance and 60 tool turns per request. |

Start Ripple using [the local startup steps](../README.md). Set the real provider settings before starting FastAPI. Keep the underlying Ripple data fictional for the demonstration. Open **Hospital preview**, select a verified request, and choose **Start coordination**. Review each exact action. **Approve proposed action** records the decision and **Resume coordination** applies the approved action. For outreach, use the donor views to produce a decline and an acceptance, then return to the coordinator. A configured live mode never silently switches to the scripted adapter.

### Groq settings

Update existing entries in the ignored `backend/.env`. Keep the current localhost CORS configuration. Replace the placeholder in the file only.

```dotenv
RIPPLE_ENVIRONMENT=development
RIPPLE_DEMO_MODE=true
RIPPLE_AGENT_PROVIDER=openai_compatible
RIPPLE_AGENT_BASE_URL=https://api.groq.com/openai/v1
RIPPLE_AGENT_MODEL=openai/gpt-oss-120b
RIPPLE_AGENT_API_KEY=<your Groq API key>
RIPPLE_AGENT_TIMEOUT_SECONDS=60
```

Groq lists GPT-OSS 120B as a production model with native local tool calling. Ripple requests one tool call at a time. On a 429, the adapter honors Groq's `Retry-After` within the remaining execution budget. A longer wait pauses the run with a safe error. Transient server failures have at most two automatic retries. Authentication failures and timeouts surface without substituting another provider. Retries only repeat the model request, before any Ripple tool side effects. [Groq models](https://console.groq.com/docs/models) · [Tool use](https://console.groq.com/docs/tool-use/overview) · [OpenAI compatibility](https://console.groq.com/docs/openai) · [Rate limits](https://console.groq.com/docs/rate-limits)

## Tools

| Native tool | Input and behavior |
| --- | --- |
| `get_verified_request`, `check_fulfillment` | No arguments. Read scoped request status and required, allocated, used and outstanding counts. |
| `check_inventory` | No arguments. Read available inventory and return screened pseudonymous unit references up to the outstanding quantity. |
| `propose_reservation` | `units`, a bounded list of distinct current unit references. Opens review for those exact stock units. |
| `search_donors` | No arguments. Read current ranked candidates using Phase 03 filters, with pseudonymous references and an exact-match indicator. |
| `request_outreach_approval` | `candidate`, a current pseudonymous candidate reference. The approval binds the donor, channel and invitation template version. |
| `send_approved_invitation` | No arguments. Consumes the current exact outreach approval and dispatches the single in-app invitation through the existing service. |
| `get_donor_responses` | No arguments. Read active invitation status, decline count and appointment presence. |
| `propose_appointment` | `slot`, morning or afternoon. Resolves an exact time and accepted invitation before seeking approval. |
| `apply_approved_action` | No arguments. Consumes the current exact reservation or appointment approval through the existing domain operation. |
| `wait_for_update` | `on`, donor or hospital. Pauses where the domain state shows a pending response or staff action. |
| `escalate` | A bounded reason code. Flags the unresolved request for staff and ends the run. |

The hospital API provides `GET /api/v1/requests/{id}/coordinator`, `POST .../coordinator/advance`, and `POST .../coordinator/actions/{action_id}/decision`. A request-scoped execution lease and exact approval state enforce replay safety at these endpoints.

## Safeguards

- Scoped, authenticated staff actions are required. Stock approvals also require qualified staff. The same approving staff member resumes execution. The coordinator never has eligibility, collection, utilization or patient-outcome tools.
- Approvals expire after 10 minutes. Approval and execution identifiers are single-use, and the immutable action and domain checks are evaluated in the same transaction as consumption. Changed stock, donor consent or appointment conditions invalidate an action that can no longer execute. Local audit events capture the resulting replan.
- Agent outreach is capped at three invitations per request. Existing Phase 03 uniqueness, consent, availability, inventory and staff-scope constraints remain in force.
- Providers receive request counts, enumerated statuses, run-local aliases and sanitized tool results. They receive no names, contact details, blood groups, hospital names, actual record IDs or trace codes. The authenticated hospital panel shows the exact human-readable proposal for review.
- There is no background polling worker that sends invitations. The view polls only for status. Progress after a donor response is resumed explicitly by staff.

## Verification and recorded evidence

| Check | Result |
| --- | --- |
| Backend pytest | 41 passed, covering invalid tool calls, approval gates, expiry, stock and consent races, concurrent leases, replanning, limits, Groq named-tool calls, provider failures and authorization. Two existing dependency deprecation warnings. |
| Native transport | Simulated Chat Completions HTTP responses exercised native tool messages, the complete adapter-driven reservation loop, sanitized outbound context and withholding of modeled reasoning. |
| Frontend Vitest | 19 passed. |
| TypeScript and production build | Passed. Vite used the runner config loader in the Windows sandbox. |
| Python dependency check | Passed. |
| Actual Groq provider | Authenticated probes against `openai/gpt-oss-120b` returned native `check_inventory`, `apply_approved_action` and `send_approved_invitation` tool calls. Both final browser runs then passed in live mode. |

### Live Groq browser evidence

The production frontend used the restarted local FastAPI backend with the configured Groq credential. The hospital dashboard showed **Live model configured**, approval requests, completed actions, donor responses and replanning events from the coordinator API. No scripted fallback was used.

- **Stock fulfillment:** 3 native tool calls, 1 proposal, 1 consumed approval and 0 replans. Groq called `check_inventory`, `propose_reservation` and `apply_approved_action`. Zero units were allocated before qualified staff approved. The approved tool reserved the two units, and a staff member separately confirmed use. The request reached `complete` and the donor inbox stayed empty.
- **Donor shortage:** 11 native tool calls, 3 proposals, 3 consumed approvals and 2 replans. Groq checked inventory and searched donors, then proposed Amina. After her decline, it ran the inventory and donor checks again and proposed Bilal. A separate hospital approval sent the second invitation. After Bilal accepted, Groq proposed the appointment and called `apply_approved_action` after fresh approval. The stored appointment was December 6, 2026 at 10:00 PKT. The run stopped in `waiting_hospital` with eligibility unset, no collection and zero units confirmed used.
- **Approval enforcement:** The first donor inbox stayed empty before approval. A donor attempting to approve the action received HTTP 403. Replaying the approved decision as staff received HTTP 409. Actual tool calls changed the corresponding inventory, invitation and appointment records through the existing domain services.

Earlier live attempts exposed two integration issues. After stock was fully allocated, the model tried to search for donors, and domain checks blocked outreach. Groq also returned HTTP 400 tool-use errors around approved execution with the broad planning prompt. The final run used state-aware tool availability, a minimal named-tool request for an already approved action, and a server-controlled pause after sending an invitation or scheduling an appointment. The model still selects the planning tools and proposes the exact action for human review. Tool errors did not grant approval or dispatch any unapproved action.

### Scripted baseline

The earlier browser rehearsals used the production frontend at localhost and a FastAPI instance in **Scripted rehearsal** mode. The following values were read from the coordinator API after clicking through the UI:

- **Scenario A:** Final status `complete`, 9 tool calls, 1 proposal, 1 consumed action and 0 replans. Recorded calls included `check_inventory` → `propose_reservation` → `apply_approved_action`. Staff confirmed the two reserved units through the existing use controls. The donor inbox had zero invitations.
- **Scenario B:** Final status `waiting_hospital`, 31 tool calls, 3 proposals, 3 consumed actions and 2 replans. The first approved invitation went to Amina, whose decline appeared in the run history. A fresh approval sent an invitation to Bilal. His acceptance triggered an appointment proposal and a separate approval. The final API record showed an appointment, no staff eligibility decision, no collected donation, and zero confirmed units used.

## Remaining work

The live demonstrations are verified for the selected Groq model and fictional records. The provider adapter supports the OpenAI-compatible Chat Completions protocol. Other native protocols require their own implementation of the provider interface. Durable agent storage, provider quotas across requests, and automatic event-worker resumption are outside this local phase. Phase 04 changes are uncommitted. Phase 05 awaits approval.
