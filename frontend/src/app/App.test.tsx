import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router";
import { describe, expect, it, vi } from "vitest";
import { App } from "./App";
import * as session from "../features/auth/AccountSession";

const testAccount = vi.hoisted(() => ({ localDemo: true, hosted: false, role: undefined as "patient" | undefined }));
vi.mock("../features/auth/AccountSession", async (importOriginal) => ({
  ...await importOriginal<typeof session>(),
  get authClient() { return testAccount.hosted ? {} : null; },
  get localDemo() { return testAccount.localDemo; },
  useAccount: () => ({ role: testAccount.role, loading: false }),
}));

function renderRoute(path: string) {
  return renderToStaticMarkup(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>);
}

describe("website routes", () => {
  it.each([
    ["/", "a family is waiting.", "Frequently asked questions"],
    ["/login", "Log in", 'autoComplete="current-password"'],
    ["/register", "Join your community of lifesavers", "Choose a role"],
    ["/register?role=donor", "Join your community of lifesavers", "Your preferences"],
    ["/find-blood", "Find blood near you", "Check availability"],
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
    expect(markup).toContain('href="/find-blood"');
  });

  it("collects donor details before creating a hosted account", () => {
    testAccount.localDemo = false;
    testAccount.hosted = true;
    try {
      const markup = renderRoute("/register?role=donor");
      for (const name of ["name", "email", "location", "bloodGroup", "available", "readyForScreening", "consent", "password"]) {
        expect(markup).toContain(`name="${name}"`);
      }
      expect(markup).toContain("Create account");
      const patient = renderRoute("/find-blood");
      expect(patient).toContain('name="bloodGroup"');
      expect(patient).not.toContain('name="password"');
    } finally {
      testAccount.hosted = false;
      testAccount.localDemo = true;
    }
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
