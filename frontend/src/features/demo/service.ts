import { api } from "../../lib/api/client";
import { bloodGroups, components, urgencies } from "./models";
import type {
  BloodGroup, BloodRequest, Candidate, DemoAction, DemoActor, DemoSnapshot, Donation,
  DonorProfile, CommunityImpact, GratitudeReview, Hospital, Impact, Invitation, Journey, RequestInput, StaffRequest, Unit,
} from "./models";

type ServerProfile = {
  name: string; email: string; blood_group_label: string; location: string; available: boolean;
  consent: boolean; ready_for_screening: boolean; recognition: boolean; service_record: boolean;
};

export function parseRequest(form: FormData, hospitals: readonly Hospital[]): RequestInput | null {
  const hospitalId = form.get("hospitalId");
  const bloodGroup = bloodGroups.find((group) => group === form.get("bloodGroup"));
  const component = (Object.keys(components) as RequestInput["component"][]).find((key) => key === form.get("component"));
  const urgency = (Object.keys(urgencies) as RequestInput["urgency"][]).find((key) => key === form.get("urgency"));
  const quantity = Number(form.get("quantity"));
  if (typeof hospitalId !== "string" || !hospitals.some(({ id }) => id === hospitalId) || !bloodGroup || !component || !urgency
      || !Number.isInteger(quantity) || quantity < 1 || quantity > 20) return null;
  return { hospitalId, bloodGroup, component, urgency, quantity };
}

export function displayGroup(group: string) { return group.replace("-", "−"); }
function apiGroup(group: BloodGroup) { return group.replace("−", "-"); }

export function localDemoToken(actor: DemoActor): string {
  const local = typeof window === "undefined" || ["localhost", "127.0.0.1", "[::1]"].includes(window.location.hostname);
  if (!local || import.meta.env.VITE_RIPPLE_DEMO !== "true") {
    throw new Error("The fictional demo is only available from a configured local installation.");
  }
  return `ripple-demo:${actor}`;
}

export async function loadDemo(actor: DemoActor, signal?: AbortSignal, token = localDemoToken(actor)): Promise<DemoSnapshot> {
  if (actor === "patient") {
    const [requests, hospitals] = await Promise.all([
      api.getAll<BloodRequest>("/requests", token, signal), api.getAll<Hospital>("/hospitals", token, signal),
    ]);
    return { role: "patient", requests: recentFirst(requests), hospitals };
  }
  if (actor === "hospital") {
    const [requests, inventory, gratitude] = await Promise.all([
      api.getAll<StaffRequest>("/requests", token, signal), api.getAll<Unit>("/inventory", token, signal),
      api.getAll<GratitudeReview>("/gratitude/pending", token, signal),
    ]);
    return { role: "hospital", requests: recentFirst(requests), inventory, gratitude };
  }
  const [profile, invitations, history, impact, journeys, community] = await Promise.all([
    api.call<ServerProfile>("/me/donor-profile", { token, signal }),
    api.getAll<Invitation>("/me/notifications", token, signal),
    api.getAll<Donation>("/me/donations", token, signal),
    api.getAll<Impact>("/me/impact", token, signal),
    api.getAll<Journey>("/me/journeys", token, signal),
    api.call<CommunityImpact>("/community/impact", { token, signal }),
  ]);
  const bloodGroup = bloodGroups.find((group) => apiGroup(group) === profile.blood_group_label);
  if (!bloodGroup) throw new Error("The donor profile has an invalid blood group.");
  return {
    role: "donor", invitations, journeys, community, history: history.sort((a, b) => b.verified_at.localeCompare(a.verified_at)),
    impact: impact.sort((a, b) => b.verified_at.localeCompare(a.verified_at)),
    donor: { name: profile.name, email: profile.email, location: profile.location, bloodGroup,
      available: profile.available, consent: profile.consent, readyForScreening: profile.ready_for_screening,
      recognition: profile.recognition, serviceRecord: profile.service_record },
  };
}

const recentFirst = <T extends BloodRequest>(items: T[]) => items.sort((a, b) => b.updated_at.localeCompare(a.updated_at));

export async function loadCandidates(id: string, signal: AbortSignal, token = localDemoToken("hospital")) {
  return api.call<Candidate[]>(`/requests/${id}/candidates`, { token, signal });
}

export function saveDonorProfile(item: DonorProfile, token: string) {
  return api.call("/me/donor-profile", { token, method: "PUT", body: {
    name: item.name, email: item.email, location: item.location, blood_group_label: apiGroup(item.bloodGroup),
    available: item.available, consent: item.consent, ready_for_screening: item.readyForScreening,
    recognition: item.recognition, service_record: item.serviceRecord,
  } });
}

export async function executeDemo(actor: DemoActor, action: DemoAction, key: string, token = localDemoToken(actor)) {
  const post = (path: string, body?: object) => api.call(path, { token, method: "POST", body, key });
  const put = (path: string, body: object) => api.call(path, { token, method: "PUT", body });

  switch (action.type) {
    case "create": {
      const input = action.input;
      return post("/requests", { hospital_id: input.hospitalId, blood_group_label: apiGroup(input.bloodGroup),
        component: input.component, urgency: input.urgency, quantity: input.quantity });
    }
    case "profile": return saveDonorProfile(action.profile, token);
    case "available": return put("/me/availability", { available: action.value });
    case "verify":
    case "reject": return post(`/requests/${action.id}/verification`, { decision: action.type });
    case "cancel": return post(`/requests/${action.id}/cancel`);
    case "reserve":
    case "release": return post(`/requests/${action.id}/inventory-check`, { outcome: action.type, unit_id: action.unitId, confirmed: action.type === "reserve" });
    case "shortage": return post(`/requests/${action.id}/inventory-check`, { outcome: "unavailable" });
    case "plan": return post(`/requests/${action.id}/plans`);
    case "approve":
    case "rejectPlan": return post(`/plans/${action.id}/decision`, { decision: action.type === "approve" ? "approve" : "reject" });
    case "dispatch": return post(`/plans/${action.id}/dispatch`);
    case "accept":
    case "decline": return post(`/invitations/${action.id}/response`, { decision: action.type });
    case "schedule": return post(`/invitations/${action.id}/appointment`, { appointment: action.appointment });
    case "eligible":
    case "ineligible": return post(`/invitations/${action.id}/eligibility`, { decision: action.type });
    case "collect": return post(`/requests/${action.id}/donations`, { invitation_id: action.invitationId, trace_code: action.traceCode, confirmed: true });
    case "use": return post(`/requests/${action.id}/utilization`, { unit_id: action.unitId, confirmed: true });
    case "gratitude": return post(`/requests/${action.id}/gratitude`, { template_id: action.template });
    case "moderateGratitude": return post(`/gratitude/${action.id}/moderation`, { decision: action.decision });
  }
}
