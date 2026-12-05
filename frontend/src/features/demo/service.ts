import { gratitudeTemplates, hospitals, initialDemo } from "./fixtures";
import { bloodGroups, components, urgencies } from "./models";
import type { DemoAction, DemoRequest, DemoSnapshot, RequestInput } from "./models";

export interface DemoService {
  load(): Promise<DemoSnapshot>;
  execute(action: DemoAction): DemoSnapshot;
}

export function parseRequest(form: FormData): RequestInput | null {
  const hospitalId = form.get("hospitalId");
  const bloodGroup = bloodGroups.find((group) => group === form.get("bloodGroup"));
  const component = (Object.keys(components) as RequestInput["component"][]).find((key) => key === form.get("component"));
  const urgency = (Object.keys(urgencies) as RequestInput["urgency"][]).find((key) => key === form.get("urgency"));
  if (typeof hospitalId !== "string" || !hospitals.some(({ id }) => id === hospitalId) || !bloodGroup || !component || !urgency) return null;
  return { hospitalId, bloodGroup, component, urgency };
}

function changeRequest(request: DemoRequest, action: Exclude<DemoAction, { type: "create" | "profile" | "available" }>, donor: DemoSnapshot["donor"]): DemoRequest {
  switch (action.type) {
    case "verify":
      if (request.stage === "submitted") return { ...request, stage: "verified" };
      break;
    case "approve":
      if (request.stage === "verified" && donor.consent && donor.available) return { ...request, stage: "approved" };
      break;
    case "accept":
      if (request.stage === "approved" && !request.declined && donor.available && donor.consent) return { ...request, stage: "appointed" };
      break;
    case "decline":
      if (request.stage === "approved" && !request.declined) return { ...request, declined: true };
      break;
    case "schedule":
      if (request.stage === "appointed" && action.appointment.trim()) return { ...request, appointment: action.appointment };
      break;
    case "collect":
      if (request.stage === "appointed" && request.appointment) return { ...request, stage: "collected" };
      break;
    case "use":
      if (request.stage === "collected") return { ...request, stage: "used", usedAt: new Date().toISOString() };
      break;
    case "gratitude":
      if (request.owned && request.stage === "used" && !request.gratitude && gratitudeTemplates.some((template) => template === action.template)) {
        return { ...request, gratitude: action.template };
      }
      break;
  }
  throw new Error("This action is unavailable for the current step.");
}

export function createDemoService(): DemoService {
  let snapshot = initialDemo();
  return {
    async load() { return snapshot; },
    execute(action) {
      if (action.type === "create") {
        snapshot = { ...snapshot, requests: [{ ...action.input, id: crypto.randomUUID(), stage: "submitted", owned: true }, ...snapshot.requests] };
      } else if (action.type === "profile") {
        snapshot = { ...snapshot, donor: action.profile };
      } else if (action.type === "available") {
        if (action.value && !snapshot.donor.consent) throw new Error("Allow invitations in your donor preferences first.");
        snapshot = { ...snapshot, donor: { ...snapshot.donor, available: action.value } };
      } else {
        if (!snapshot.requests.some(({ id }) => id === action.id)) throw new Error("This demo request could not be found.");
        snapshot = {
          ...snapshot,
          requests: snapshot.requests.map((request) => request.id === action.id ? changeRequest(request, action, snapshot.donor) : request),
        };
      }
      return snapshot;
    },
  };
}
