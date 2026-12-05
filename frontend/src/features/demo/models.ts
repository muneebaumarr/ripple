export const bloodGroups = ["A+", "A−", "B+", "B−", "AB+", "AB−", "O+", "O−"] as const;
export const components = { red_cells: "Red cells", platelets: "Platelets", plasma: "Plasma" } as const;
export const urgencies = { routine: "Routine", soon: "Soon", urgent: "Urgent" } as const;

export type BloodGroup = typeof bloodGroups[number];
export type Component = keyof typeof components;
export type Urgency = keyof typeof urgencies;
export type RequestInput = { hospitalId: string; bloodGroup: BloodGroup; component: Component; urgency: Urgency; quantity: number };
export type Stage = "submitted" | "verified" | "approved" | "appointed" | "collected" | "used" | "rejected" | "cancelled";
export type DemoActor = "patient" | "hospital" | "amina" | "bilal";
export type DonorActor = Extract<DemoActor, "amina" | "bilal">;
export type Hospital = { id: string; name: string; area: string };
export type Summary = { id: string; hospital_name: string; component: Component; blood_group_label?: string; urgency?: Urgency };
export type BloodRequest = Summary & {
  hospital_id: string;
  progress: Stage;
  outreach_started: boolean;
  status: "submitted" | "verified" | "rejected" | "cancelled" | "fulfilled";
  inventory_outcome: "unchecked" | "reserved" | "unavailable";
  quantity: number;
  allocated_quantity: number;
  utilized_quantity: number;
  updated_at: string;
  gratitude_available: boolean;
  gratitude_shared: boolean;
  gratitude_pending: boolean;
  gratitude_rejected: boolean;
};
export type Unit = { id: string; component: Component; blood_group_label: string; trace_code: string; state: "available" | "reserved" | "used"; donation_id: string | null };
export type Plan = { id: string; donor_id: string; donor_name: string; donor_location: string; status: "pending_approval" | "approved" | "rejected" | "dispatched" | "closed" };
export type Invitation = Summary & { status: "pending" | "accepted" | "declined" | "closed"; quantity: number; appointment: string | null; collected: boolean };
export type StaffInvitation = Invitation & { eligibility: "eligible" | "ineligible" | null };
export type StaffRequest = BloodRequest & { allocations: Unit[]; compatible_stock: Unit[]; active_plan: Plan | null; active_invitation: StaffInvitation | null };
export type Candidate = { id: string; name: string; location: string; blood_group_label: string; exact_group: boolean };
export type Donation = Summary & { verified_at: string; used_at: string | null };
export type Impact = Summary & { verified_at: string; gratitude: string | null };
export type Milestone = { kind: "accepted" | "appointment" | "collection" | "allocation" | "utilization"; at: string; appointment_at: string | null };
export type Certificate = { reference: string; donor_name: string; donation_date: string; verification_status: "Collection verified"; fictional_demo: boolean };
export type Journey = { id: string; hospital_name: string; milestones: Milestone[]; certificate: Certificate | null };
export type CommunityImpact = { registered_donors: number; verified_donations: number; fulfilled_requests: number; verified_utilizations: number; fictional_demo: boolean };
export type GratitudeReview = { id: string; message: string; submitted_at: string; status: "pending" | "approved" | "rejected" };

export type DonorProfile = {
  name: string;
  email: string;
  bloodGroup: BloodGroup;
  location: string;
  available: boolean;
  consent: boolean;
  readyForScreening: boolean;
  recognition: boolean;
  serviceRecord: boolean;
};

export type DemoSnapshot =
  | { role: "patient"; requests: BloodRequest[]; hospitals: Hospital[] }
  | { role: "hospital"; requests: StaffRequest[]; inventory: Unit[]; gratitude: GratitudeReview[] }
  | { role: "donor"; donor: DonorProfile; invitations: Invitation[]; history: Donation[]; impact: Impact[]; journeys: Journey[]; community: CommunityImpact };

export type GratitudeTemplate = "kindness" | "showing_up";
export const gratitudeChoices: Record<GratitudeTemplate, string> = {
  kindness: "Thank you for taking the time to give. Your kindness meant a great deal.",
  showing_up: "Thank you for showing up for someone you have never met.",
};

export type DemoAction =
  | { type: "create"; input: RequestInput }
  | { type: "profile"; profile: DonorProfile }
  | { type: "available"; value: boolean }
  | { type: "verify" | "reject" | "cancel" | "accept" | "decline" | "shortage" | "plan" | "dispatch" | "approve" | "rejectPlan"; id: string }
  | { type: "reserve" | "release" | "use"; id: string; unitId: string }
  | { type: "collect"; id: string; invitationId: string; traceCode: string }
  | { type: "schedule"; id: string; appointment: string }
  | { type: "eligible" | "ineligible"; id: string }
  | { type: "gratitude"; id: string; template: GratitudeTemplate }
  | { type: "moderateGratitude"; id: string; decision: "approve" | "reject" };
