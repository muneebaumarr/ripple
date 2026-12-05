import { describe, expect, it } from "vitest";
import { parseDonor } from "../auth/DonorOnboarding";
import { gratitudeTemplates } from "./fixtures";
import { createDemoService, parseRequest } from "./service";

function form(values: Record<string, string>) {
  const data = new FormData();
  for (const [key, value] of Object.entries(values)) data.set(key, value);
  return data;
}

describe("demo request and profile forms", () => {
  it("rejects incomplete, unknown and tampered selections", () => {
    expect(parseRequest(form({ hospitalId: "cedar", bloodGroup: "O+" }))).toBeNull();
    expect(parseRequest(form({ hospitalId: "unknown", bloodGroup: "O+", component: "plasma", urgency: "soon" }))).toBeNull();
    expect(parseRequest(form({ hospitalId: "cedar", bloodGroup: "O+", component: "plasma", urgency: "soon" }))).toEqual(
      { hospitalId: "cedar", bloodGroup: "O+", component: "plasma", urgency: "soon" },
    );
  });

  it("validates donor fields and requires consent before marking availability", () => {
    const details = { name: "Amina", email: "amina@example.test", bloodGroup: "O+", location: "Islamabad", available: "on" };
    expect(parseDonor(form({ ...details, email: "wrong" }))).toBeNull();
    expect(parseDonor(form({ ...details, name: "  " }))).toBeNull();
    expect(parseDonor(form(details))?.available).toBe(false);
    expect(parseDonor(form({ ...details, consent: "on", recognition: "on" }))).toMatchObject({ available: true, consent: true, recognition: true, serviceRecord: false });
  });
});

describe("fictional workflows", () => {
  it("shares progress across roles and distinguishes collection from use", async () => {
    const service = createDemoService();
    const { requests } = service.execute({ type: "create", input: { hospitalId: "cedar", bloodGroup: "O+", component: "red_cells", urgency: "soon" } });
    const id = requests[0]!.id;
    expect(() => service.execute({ type: "approve", id })).toThrow();
    service.execute({ type: "verify", id });
    service.execute({ type: "approve", id });
    service.execute({ type: "accept", id });
    expect(() => service.execute({ type: "collect", id })).toThrow();
    service.execute({ type: "schedule", id, appointment: "Saturday at 10:00 AM" });
    service.execute({ type: "collect", id });
    expect((await service.load()).requests[0]?.stage).toBe("collected");
    expect(() => service.execute({ type: "gratitude", id, template: gratitudeTemplates[0] })).toThrow();
    service.execute({ type: "use", id });
    service.execute({ type: "gratitude", id, template: gratitudeTemplates[0] });
    expect(() => service.execute({ type: "gratitude", id, template: gratitudeTemplates[0] })).toThrow();
    expect((await service.load()).requests[0]).toMatchObject({ stage: "used", gratitude: gratitudeTemplates[0] });
  });

  it("honors availability and decline without scheduling a visit", async () => {
    const service = createDemoService();
    const id = "demo-invitation";
    service.execute({ type: "available", value: false });
    expect(() => service.execute({ type: "accept", id })).toThrow();
    service.execute({ type: "decline", id });
    service.execute({ type: "available", value: true });
    expect(() => service.execute({ type: "accept", id })).toThrow();
    expect((await service.load()).requests.find((request) => request.id === id)).toMatchObject({ declined: true, stage: "approved" });
  });
});
