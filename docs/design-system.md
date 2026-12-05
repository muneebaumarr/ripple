# Ripple design system

The approved Phase 02 website is the visual and editorial reference. Use the rendered screens and the [review screenshots](phase-02-report.md#screenshots) alongside the existing [CSS tokens](../frontend/src/styles.css) and reusable components. Backend integration can change data, permissions, and state transitions. Preserve the layout, typography, images, icon treatment, and approved copy unless the user separately approves a design change.

## Brand and typography

- Use the heart drop wordmark from the shared [Brand component](../frontend/src/components/Navbar.tsx). The deep red droplet has a white heart at its center and sits beside “Ripple.” Use it consistently in the header and footer.
- Use self-hosted Plus Jakarta Sans Variable for body text and controls. The landing headline uses a serif display face with compact spacing and deep burgundy emphasis. Use the shared section title style for dashboards and keep paragraph line spacing generous.
- Use Lucide glyphs for recognizable actions. The dimensional `ripple-icon` treatment pairs a deep red glyph with a soft blush tile, a light edge and a subtle shadow. Use it for items such as journey steps, registration choices and donor shortcuts. Keep standalone interaction icons simple. Pair icons with visible labels and hide decorative glyphs from assistive technology.

| Token | Value | Use |
| --- | --- | --- |
| Deep red | `#A52B35` | Primary actions, links, wordmark and emphasis |
| Soft rose | `#F9E9E7` | Demo banner, welcome surfaces and gratitude |
| Warm white | `#FAF8F4` | Page canvas |
| Charcoal | `#252525` | Body text and standard headings |
| Hope green | `#527B65` | Verified and connected accents with explicit text |
| Deep burgundy | `#601B25` | Emotional headlines and donor emphasis |
| Muted warm ink | `#65504E` | Supporting copy and image captions |

## Photography

Use respectful, documentary-style images with warm daylight, natural expressions and muted color. The landing hero uses a generated fictional scene of a child receiving blood while a parent holds their hand. Keep the transfusion bag, the child’s face, the parent’s hand and the fictional image caption visible. Keep the volunteer image in the role picker and the donor community image. Earlier imagery has generation provenance in the [Phase 02 report](phase-02-report.md#screenshots). Retain visible disclosure when an image could be read as a real donor story. Use local compressed assets, documented rights or consent for replacements, descriptive alt text for informative images and empty alt text for decorative images. Reserve the display area, give the leading hero photo high priority and lazy-load below-the-fold imagery.

## Responsive layout

| Screen | Approved structure |
| --- | --- |
| Landing | Compact navigation, headline and photography, donor and patient actions, journey, verified impact, community participation, FAQs and closing invitation. Use a split hero on wide screens and stack the copy and actions above the photo on mobile. |
| Onboarding | Centered warm card, branded header, back link and two-step progress. Present the volunteer image and donor or patient role choice before opening the chosen form. |
| Donor | Welcome and availability, nearby requests banner, donation shortcuts, appointments and history, verified impact and optional recognition. Keep the community section below the workflow. |
| Patient | Shared demo banner and role navigation. Put the request form and status timeline alongside each other where space allows. Stack them on narrow screens. Show optional anonymous gratitude only after verified use. |
| Hospital | Shared demo banner and role navigation. Use the same section cards, status labels, typography, buttons and inputs as patient and donor views. Group review, inventory, outreach, appointments, collection and utilization in their existing order. |

Use the shared `site-width`, Card, Badge, Button, Input and Select. Preserve the sidebar on desktop and the wrapping role navigation on smaller screens. Keep visible focus, a skip link, labeled form controls, explicit status text, and announced loading, empty, error and success states. Verify reflow and keyboard navigation using the production build. [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

## Approved copy

- Landing headline “Somewhere, a family is waiting.” Supporting copy “For a child who needs blood, a stranger’s kindness can mean another chance.” Actions “Join as a donor” and “I need blood.”
- Onboarding “Join your community of lifesavers” and “One small act can mean everything.” Role choices “I want to help” and “I need blood.”
- Donor “Your kindness can help someone today.” Use “Donate when you are ready,” “Nearby blood requests,” and “See where your kindness went.”
- Use “Donation completed” after verified collection and “Blood use verified by the hospital” after verified utilization. Keep requests, impact counts and gratitude grounded in their corresponding records. Identify fictional demo content and keep recipient identity private.

Write warmly and plainly. Keep participation voluntary, make declining easy, make gratitude optional and omit unverified claims about outcomes. Avoid jargon and hyphens in public copy.
