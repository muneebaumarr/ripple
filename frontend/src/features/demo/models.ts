export const bloodGroups = ["A+", "A−", "B+", "B−", "AB+", "AB−", "O+", "O−"] as const;
export const components = { red_cells: "Red cells", platelets: "Platelets", plasma: "Plasma" } as const;
export const urgencies = { routine: "Routine", soon: "Soon", urgent: "Urgent" } as const;

export type BloodGroup = typeof bloodGroups[number];
export type Component = keyof typeof components;
export type Urgency = keyof typeof urgencies;
export type RequestInput = { hospitalId: string; bloodGroup: BloodGroup; component: Component; urgency: Urgency };
export type Stage = "submitted" | "verified" | "approved" | "appointed" | "collected" | "used";
export type DemoRequest = RequestInput & {
  id: string;
  stage: Stage;
  owned: boolean;
  declined?: boolean;
  appointment?: string;
  usedAt?: string;
  gratitude?: string;
};

export type DonorProfile = {
  name: string;
  email: string;
  bloodGroup: BloodGroup;
  location: string;
  available: boolean;
  consent: boolean;
  recognition: boolean;
  serviceRecord: boolean;
};

export type DemoSnapshot = { requests: readonly DemoRequest[]; donor: DonorProfile };
export type DemoAction =
  | { type: "create"; input: RequestInput }
  | { type: "profile"; profile: DonorProfile }
  | { type: "available"; value: boolean }
  | { type: "verify" | "approve" | "accept" | "decline" | "collect" | "use"; id: string }
  | { type: "schedule"; id: string; appointment: string }
  | { type: "gratitude"; id: string; template: string };
