# Ripple demo video script

**Target length: 7 minutes.** Sign in before recording using separate browser profiles for the patient, hospital, first donor, and alternative donor. Use only fictional records and hide browser autofill, environment files, credentials, and tokens.

| Time | Show | Say |
| --- | --- | --- |
| 0:00–0:45 | Landing page and demo notice | “When someone needs blood, families and hospital teams can spend precious time figuring out what is available and who can help. Ripple is our hackathon prototype for coordinating those steps with clear oversight. Everything in this demonstration is fictional.” |
| 0:45–1:25 | Public Find Blood form, then a fictional volunteer response | “This public preview shows what searching for help could feel like. I can enter an area and see clearly labeled sample volunteers. The response here is simulated. Now I’ll switch to the verified hospital workflow.” |
| 1:25–2:15 | Patient creates a request. Hospital verifies it and checks inventory. | “The patient submits a request, and hospital staff verify it before the coordinator can act. We’re using an inventory shortage to show how Ripple handles a change of plan.” |
| 2:15–3:25 | Coordinator tool history and first approval | “The coordinator uses live Groq tool calling to check inventory and find eligible volunteer candidates. The tools read Ripple’s records and follow compatibility and consent rules. Before outreach, hospital staff review the exact proposed action and approve it.” |
| 3:25–4:45 | First donor declines. Return to hospital and advance coordinator. Approve second invitation. | “This donor can’t help today. Ripple records that response and replans. The next invitation needs a fresh hospital approval. The first approval cannot be reused.” |
| 4:45–5:45 | Second donor accepts. Staff review and approve the appointment. | “The alternative donor accepts. Ripple proposes an appointment, and hospital staff approve it. The hospital remains responsible for screening, collection, and utilization.” |
| 5:45–6:35 | Staff verify fictional collection and utilization, then open donor impact | “After staff record collection and confirm utilization, the donor sees milestones supported by those records. Ripple shows what the hospital verified, without claiming any patient outcome.” |
| 6:35–7:00 | Show repository and closing slide | “React is the frontend, FastAPI runs the workflow, Supabase Auth and PostgreSQL protect and persist records, and Groq powers native tool calling. Ripple gives donors, patients, and hospital teams one place to follow verified progress.” |

If a hosted service is slow, use a recorded segment from the same verified run and label it as a recorded replay. Keep the demonstration on fictional records and omit any screen that displays account secrets.
