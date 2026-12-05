import type { DemoSnapshot } from "./models";

export const hospitals = [
  { id: "cedar", name: "Cedar Community Hospital", area: "Islamabad" },
  { id: "meadow", name: "Meadow Blood Centre", area: "Rawalpindi" },
] as const;

export const inventory = [
  { component: "Red cells", available: 4 },
  { component: "Platelets", available: 2 },
  { component: "Plasma", available: 6 },
];

export const gratitudeTemplates = [
  "Thank you for taking the time to give. Your kindness meant a great deal.",
  "Thank you for showing up for someone you have never met.",
] as const;

export function initialDemo(): DemoSnapshot {
  const request = { hospitalId: "cedar", bloodGroup: "O+" as const, component: "red_cells" as const, urgency: "soon" as const };
  return {
    donor: { name: "Amina", email: "amina@example.test", bloodGroup: "O+", location: "Islamabad", available: true, consent: true, recognition: false, serviceRecord: false },
    requests: [
      { ...request, id: "demo-pending", stage: "submitted", owned: true },
      { ...request, id: "demo-invitation", stage: "approved", owned: false },
      { ...request, id: "demo-visit", stage: "appointed", appointment: "Saturday at 10:00 AM", owned: false },
      { ...request, id: "demo-impact", stage: "used", owned: true, usedAt: "2026-11-26T12:00:00Z", gratitude: gratitudeTemplates[0] },
    ],
  };
}
