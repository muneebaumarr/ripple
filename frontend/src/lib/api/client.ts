export interface HealthResponse {
  status: "ok";
  service: "ripple";
}

interface ErrorResponse {
  code: string;
  message: string;
  correlation_id: string;
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly correlationId?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

function isRecord(payload: unknown): payload is Record<string, unknown> {
  return typeof payload === "object" && payload !== null;
}

function isErrorResponse(payload: unknown): payload is ErrorResponse {
  return isRecord(payload)
    && typeof payload.code === "string"
    && typeof payload.message === "string"
    && typeof payload.correlation_id === "string";
}

function isHealthResponse(payload: unknown): payload is HealthResponse {
  return isRecord(payload) && payload.status === "ok" && payload.service === "ripple";
}

const defaultBaseUrl = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

export function createApiClient(baseUrl = defaultBaseUrl, request: typeof fetch = fetch) {
  const healthUrl = `${baseUrl.replace(/\/+$/, "")}/health`;

  return {
    async getHealth(signal?: AbortSignal): Promise<HealthResponse> {
      const response = await request(healthUrl, { signal, headers: { Accept: "application/json" } });
      const payload: unknown = await response.json().catch(() => null);

      if (!response.ok) {
        if (isErrorResponse(payload)) {
          throw new ApiError(response.status, payload.code, payload.message, payload.correlation_id);
        }
        throw new ApiError(response.status, "http_error", "The service could not respond.");
      }

      if (!isHealthResponse(payload)) {
        throw new ApiError(response.status, "invalid_response", "The service returned an unexpected response.");
      }

      return payload;
    },
  };
}

export const api = createApiClient();
