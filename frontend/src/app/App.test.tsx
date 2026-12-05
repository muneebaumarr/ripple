import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";
import { App } from "./App";
import * as session from "../features/auth/AccountSession";

const testAccount = vi.hoisted(() => ({ localDemo: true, role: undefined as "patient" | undefined }));
vi.mock("../features/auth/AccountSession", async (importOriginal) => ({
  ...await importOriginal<typeof session>(),
  authClient: null,
  get localDemo() { return testAccount.localDemo; },
  useAccount: () => ({ role: testAccount.role, loading: false }),
}));

function renderRoute(path: string) {
  return renderToStaticMarkup(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>);
}

describe("website routes", () => {
  it.each([
    ["/", "Every donation.", "Frequently asked questions"],
    ["/login", "Log in", 'autoComplete="current-password"'],
    ["/register", "Join your community of lifesavers", "Choose a role"],
    ["/register?role=donor", "Join your community of lifesavers", "Your preferences"],
    ["/register?role=patient", "Join your community of lifesavers", 'autoComplete="new-password"'],
    ["/donor", "Your kindness can help someone today.", "Loading records"],
    ["/patient", "Patient and family view", "Create a blood request"],
    ["/hospital", "Hospital preview", "fictional"],
    ["/unknown", "Page unavailable", "Return home"],
  ])("renders %s", (path, heading, content) => {
    const markup = renderRoute(path);
    expect(markup).toContain(heading);
    expect(markup).toContain(content);
  });

  it("links both hero actions to the right public registration path", () => {
    const markup = renderRoute("/");
    expect(markup).toContain('href="/register?role=donor"');
    expect(markup).toContain('href="/register?role=patient"');
  });

  it.each(["hospital", "admin"])("does not register a public %s role", (role) => {
    const markup = renderRoute(`/register?role=${role}`);
    expect(markup).toContain("Choose a role");
    expect(markup).not.toContain('name="password"');
    expect(markup).not.toContain('name="role"');
  });

  it("protects individual dashboards and displays only the trusted role outside local demo mode", () => {
    testAccount.localDemo = false;
    try {
      expect(renderRoute("/hospital")).not.toContain("Hospital preview");
      testAccount.role = "patient";
      expect(renderRoute("/hospital")).not.toContain("Hospital preview");
      const patient = renderRoute("/patient");
      expect(patient).toContain("Create a blood request");
      expect(patient).not.toContain('href="/hospital" data-discover="true" class="block');
    } finally {
      testAccount.role = undefined;
      testAccount.localDemo = true;
    }
  });
});
