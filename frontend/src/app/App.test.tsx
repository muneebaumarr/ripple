import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router";
import { describe, expect, it } from "vitest";
import { App } from "./App";

describe("foundation routes", () => {
  it.each([
    ["/", "Every donation.", "Main navigation"],
    ["/login", "Log in", "Accounts will be available"],
    ["/register", "Join Ripple", "Accounts will be available"],
    ["/donor", "Donor view", "Checking service connection"],
    ["/patient", "Patient and family view", "Checking service connection"],
    ["/hospital", "Hospital view", "Checking service connection"],
    ["/unknown", "Page unavailable", "Return home"],
  ])("renders %s with its expected content", (path, heading, content) => {
    const markup = renderToStaticMarkup(
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>,
    );
    expect(markup).toMatch(new RegExp(`<h1[^>]*>[^<]*${heading.replace(".", "\\.")}`));
    expect(markup).toContain(content);
  });
});
