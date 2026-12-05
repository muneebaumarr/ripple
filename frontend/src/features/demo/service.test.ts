import { describe, expect, it } from "vitest";
import { parseDonor } from "../auth/DonorOnboarding";
import { parseRequest } from "./service";

function form(values: Record<string, string>) {
  const data = new FormData();
  for (const [key, value] of Object.entries(values)) data.set(key, value);
  return data;
}

describe("request and profile forms", () => {
  const hospitals = [{ id: "cedar", name: "Cedar", area: "Islamabad" }];
  const request = { hospitalId: "cedar", bloodGroup: "O+", component: "plasma", urgency: "soon", quantity: "2" };

  it("rejects incomplete, unknown and tampered selections", () => {
    expect(parseRequest(form({ hospitalId: "cedar", bloodGroup: "O+" }), hospitals)).toBeNull();
    expect(parseRequest(form({ ...request, hospitalId: "unknown" }), hospitals)).toBeNull();
    expect(parseRequest(form({ ...request, quantity: "2.5" }), hospitals)).toBeNull();
    expect(parseRequest(form({ ...request, quantity: "21" }), hospitals)).toBeNull();
    expect(parseRequest(form(request), hospitals)).toEqual({ ...request, quantity: 2 });
  });

  it("validates donor fields and captures consent and willingness for screening separately", () => {
    const details = { name: "Amina", email: "amina@example.test", bloodGroup: "O+", location: "Islamabad", available: "on" };
    expect(parseDonor(form({ ...details, email: "wrong" }))).toBeNull();
    expect(parseDonor(form({ ...details, name: "  " }))).toBeNull();
    expect(parseDonor(form(details))?.available).toBe(false);
    expect(parseDonor(form({ ...details, consent: "on", recognition: "on" }))).toMatchObject({ available: true, consent: true, recognition: true, readyForScreening: false });
    expect(parseDonor(form({ ...details, readyForScreening: "on" }))?.readyForScreening).toBe(true);
  });
});
