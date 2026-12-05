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
