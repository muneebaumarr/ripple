# Phase 02 completion report

## Website and demo

- The public landing page includes the approved headline and actions, a four-step illustrated journey, verified impact and participation sections, frequently asked questions, and a closing invitation.
- Public role selection offers donor and patient paths. Login and patient registration provide accessible preview forms. Donor onboarding captures fictional contact details, blood group, area, availability, consent and optional recognition or service preferences. No account or privileged role is granted.
- The donor dashboard shows local demo invitations, response controls, appointments, donation history, a dated impact timeline, anonymous gratitude and optional recognition or service records.
- The patient dashboard supports creating a request, seeing hospital verification and fulfillment progress, and optionally sharing a template thank you after verified use.
- The hospital preview covers pending and verified requests, fictional inventory, a synthetic outreach candidate, explicit approval, appointment management, collection and utilization confirmation.
- Typed, session-local demo services and separate fixtures back the dashboards. The existing typed client calls the live FastAPI health endpoint. The Git ignore exception exposes the existing API client and test for review. Vite's local cache remains ignored.

## Verification

| Check | Result |
| --- | --- |
| Backend pytest | 7 passed. Two existing dependency deprecation warnings. |
| Frontend Vitest | 19 passed across three test files. Tests cover route and role navigation, form validation, invitation availability and decline, appointment prerequisites, separate collection and utilization, and gratitude constraints. |
| TypeScript | Passed. |
| Vite production build | Passed. |
| Browser and routes | Headless Chrome loaded the production preview and all public and dashboard routes, including the missing page and a privileged registration URL. The health badge confirmed a live connection to the backend. |
| Responsive visuals | Checked 1440, 768 and 390 pixel viewports across the site, with an additional 320 pixel check on the patient and hospital dashboards. Both dashboards fit all four viewport widths. Desktop and mobile screenshots were captured and reviewed. |
| Keyboard and forms | Chrome reached the skip link with Tab and moved focus to main content with Enter. Each visible patient and hospital input and select had an associated label, and each dashboard had one main heading. |
| Browser interactions | Confirmed required form validation and request submission. Exercised hospital verification, outreach approval, donor acceptance, appointment scheduling, collection, use confirmation, and anonymous gratitude across the demo views. |

Vitest and the production build used Vite's runner config loader in the Windows sandbox.

## Patient and hospital acceptance audit

| View | Phase 02 criteria | Result |
| --- | --- | --- |
| Patient request | Create a request with hospital, blood group, component and urgency | Four labeled required fields. Incomplete submissions stay in the form. A valid request appears in the patient's list and in the hospital's pending queue. |
| Patient progress | Timeline, hospital verification and fulfillment status | Each request shows its current step. Hospital verification, donor acceptance, collection and confirmed use appear as distinct steps. |
| Patient gratitude | Anonymous gratitude after verified use | The demo offers approved templates after verified use. The donor sees the message without the patient's identity. |
| Hospital review | Pending verification, inventory and verified requests | Pending and verified queues are separate and verified requests move between them. Inventory displays labeled fictional component stock. |
| Hospital coordination | Potential donor, outreach approval and appointment management | A synthetic candidate is shown for review. Explicit approval opens a demo invitation. An accepted invitation can be scheduled or rescheduled. |
| Hospital confirmation | Collection and blood utilization verification | Collection requires an appointment. Confirming use is a separate action after collection and updates the patient and donor views. |

Both dashboards use the approved warm canvas, rose demo banner, common cards and controls, semantic status labels and responsive role navigation. These criteria are satisfied for the Phase 02 demo. The hospital preview does not confer staff privileges or perform real clinical verification.

## Asset, accessibility and workspace audit

- **Image provenance.** All three shipped photos were generated for Ripple from text prompts and depict fictional people. The supplied visual references informed presentation and are absent from the shipped assets. The applicable terms describe output ownership between the user and OpenAI, subject to law and the terms. Generated outputs may be similar to other outputs. See the prompts below. [OpenAI Terms of Use](https://openai.com/policies/row-terms-of-use/#content)
- **Image loading.** In a cache-disabled Chrome run, the three JPEGs decoded and returned encoded bodies of 207,902 bytes for the donor portrait, 289,470 bytes for onboarding and 221,286 bytes for the donor community image. Each declares intrinsic dimensions while retaining the approved crop. The hero has high fetch priority, the onboarding image decodes asynchronously, and the below-the-fold community image uses lazy loading. These local measurements cover image delivery. Deployed speed will depend on hosting and network conditions.
- **Contrast.** Sampled text pairs measured 7.01:1 for white on deep red, 14.45:1 for charcoal on warm white, 10.61:1 for burgundy on soft rose and 6.78:1 for the verified badge. The unfocused input and select border measured 2.20:1 against white, below the 3:1 non-text contrast benchmark when that boundary is needed to identify a control. The approved color remains in place pending review. This was a targeted accessibility review. [WCAG 2.2 contrast guidance](https://www.w3.org/TR/WCAG22/#non-text-contrast)
- **Commit readiness.** Reviewed all tracked changes, nonignored untracked files, and the local test script and browser-profile directory inventory under `backend/.local`. The worktree scan found no likely credential strings or unintended generated paths. Git ignores real environment files, browser profiles, local test scripts, virtual environments, dependency folders, caches and build output. The three web images and six linked screenshots are deliberate review assets. The index is empty and the phase remains uncommitted.

## Screenshots

- [Desktop landing](phase-02-screenshots/landing-desktop.jpg)
- [Mobile landing](phase-02-screenshots/landing-mobile.jpg)
- [Mobile onboarding](phase-02-screenshots/onboarding-mobile.jpg)
- [Desktop donor](phase-02-screenshots/donor-desktop.jpg)
- [Mobile donor](phase-02-screenshots/donor-mobile.jpg)
- [Mobile hospital preview](phase-02-screenshots/hospital-mobile.jpg)

The reference-led design refresh adds an illustrated onboarding introduction and donor shortcuts and uses verified demo data for request counts and impact. The [original community image](../frontend/public/images/community-donation.jpg) now appears in the donor community section. Photos were created with the built-in ImageGen tool, encoded as web JPEGs, and depict fictional people.

[Landing photo](../frontend/public/images/donor-in-chair.jpg) prompt:

> Create a realistic editorial campaign photograph for Ripple, a blood donation nonprofit. Portrait 4:5 composition, friendly adult Pakistani man with wavy dark hair in a burgundy shirt relaxing in a modern blood donation chair, looking naturally at camera, soft smile, neutral warm clinic and nurse softly blurred in background, ivory and muted rose palette, daylight. Frame head and shoulders near center, with enough space to crop. No needles, visible blood, text, badges or logos. Fictional people, professional documentary photography.

[Onboarding photo](../frontend/public/images/ripple-volunteers.jpg) prompt:

> Photoreal editorial photograph, landscape 3:2, for a community blood donation website onboarding. Three adult Pakistani community volunteers wearing casual warm red, ivory and muted olive clothes, warm natural smiles while getting to know one another in a bright community center, documentary candid photography, natural skin texture and window light. Composition places the faces in the center safe area, no logos or visible text, no medical equipment, no actual identifiable people.

Original community image prompt:

> Photorealistic editorial hero image for Ripple, a Pakistani community blood donation project. A young adult Pakistani woman volunteer in a light rose blouse sits in a modern community donation center, smiling softly and conversing with a Pakistani woman nurse in olive green scrubs seated beside her. Candid human connection, understated and dignified, faces in three quarter view, no one posed for the camera. Natural window light, subtle grain, warm ivory walls, dusty rose and soft green. Landscape 3:2 framing, both faces in center safe area. No visible blood, needles, medical records, branding, typography or watermark. Fictional people.

## Integration requirements

Workflow changes reset on reload. Hospitals, donor availability and inventory are fixtures. The candidate is a demonstration fixture and the page makes no suitability decisions. Recognition and service records are demo summaries. Authentication, durable records, hospital access checks, inventory rules and outreach delivery require the approved backend and Supabase integration. Hospital and administrator membership must come from the server. The final hackathon implementation still requires actual provider-independent LLM tool calling in the coordination phase.

Work is ready for review on `feature/app`. The backend workflows and teammate-owned Supabase files were untouched. Phase 03 awaits approval.
