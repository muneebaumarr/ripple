import { describe, expect, it, vi } from "vitest";
import { ApiError, createApiClient } from "./client";

describe("health client", () => {
  const baseUrl = "http://localhost:8000/api/v1/";

  it("calls the versioned endpoint and validates the response", async () => {
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      Response.json({ status: "ok", service: "ripple" }),
    );
    const signal = new AbortController().signal;

    await expect(createApiClient(baseUrl, fetchMock).getHealth(signal)).resolves.toEqual({
      status: "ok",
      service: "ripple",
    });
    expect(fetchMock).toHaveBeenCalledWith("http://localhost:8000/api/v1/health", {
      signal,
      headers: { Accept: "application/json" },
    });
  });

  it("preserves the backend error code and correlation ID", async () => {
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(
      Response.json(
        { code: "service_unavailable", message: "Service unavailable", correlation_id: "test-id" },
        { status: 503 },
      ),
    );

    await expect(createApiClient(baseUrl, fetchMock).getHealth()).rejects.toMatchObject({
      status: 503,
      code: "service_unavailable",
      correlationId: "test-id",
    } satisfies Partial<ApiError>);
  });

  it("rejects an invalid success body", async () => {
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(new Response("<html></html>"));

    await expect(createApiClient(baseUrl, fetchMock).getHealth()).rejects.toMatchObject({
      code: "invalid_response",
    });
  });
});

describe("workflow client", () => {
  const baseUrl = "http://localhost:8000/api/v1";

  it("sends a bearer token and idempotency key with typed command data", async () => {
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValue(Response.json({ id: "record" }));
    const client = createApiClient(baseUrl, fetchMock);

    await expect(client.call<{ id: string }>("/requests", {
      token: "fixture", method: "POST", key: "operation-1", body: { quantity: 2 },
    })).resolves.toEqual({ id: "record" });
    expect(fetchMock).toHaveBeenCalledWith(baseUrl + "/requests", expect.objectContaining({
      method: "POST",
      body: '{"quantity":2}',
      headers: { Accept: "application/json", Authorization: "Bearer fixture", "Idempotency-Key": "operation-1", "Content-Type": "application/json" },
    }));
  });

  it("reads all pages using the server cursor", async () => {
    const fetchMock = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json({ items: [{ id: "one" }], next_cursor: "a/b" }))
      .mockResolvedValueOnce(Response.json({ items: [{ id: "two" }], next_cursor: null }));
    const client = createApiClient(baseUrl, fetchMock);

    await expect(client.getAll<{ id: string }>("/requests", "fixture")).resolves.toEqual([{ id: "one" }, { id: "two" }]);
    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      baseUrl + "/requests?limit=50", baseUrl + "/requests?limit=50&cursor=a%2Fb",
    ]);
  });
});
