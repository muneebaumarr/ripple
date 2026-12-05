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
  const root = baseUrl.replace(/\/+$/, "");
  type Options = { token?: string; signal?: AbortSignal; method?: "POST" | "PUT"; body?: object; key?: string };

  async function call<T>(path: string, { token, signal, method, body, key }: Options = {}): Promise<T> {
      const headers: Record<string, string> = { Accept: "application/json" };
      if (token) headers.Authorization = `Bearer ${token}`;
      if (key) headers["Idempotency-Key"] = key;
      const init: RequestInit = { signal, headers };
      if (method) init.method = method;
      if (body) {
        headers["Content-Type"] = "application/json";
        init.body = JSON.stringify(body);
      }
      const response = await request(root + path, init);
      const payload: unknown = await response.json().catch(() => null);

      if (!response.ok) {
        if (isErrorResponse(payload)) {
          throw new ApiError(response.status, payload.code, payload.message, payload.correlation_id);
        }
        throw new ApiError(response.status, "http_error", "The service could not respond.");
      }

      if (payload === null) {
        throw new ApiError(response.status, "invalid_response", "The service returned an unexpected response.");
      }
      return payload as T;
  }

  return {
    call,
    async getAll<T>(path: string, token: string, signal?: AbortSignal): Promise<T[]> {
      const items: T[] = [];
      let cursor: string | null = null;
      do {
        const page: { items: T[]; next_cursor: string | null } = await call(path + "?limit=50" + (cursor ? `&cursor=${encodeURIComponent(cursor)}` : ""), { token, signal });
        items.push(...page.items);
        cursor = page.next_cursor;
      } while (cursor);
      return items;
    },
    async getHealth(signal?: AbortSignal): Promise<HealthResponse> {
      const payload = await call<unknown>("/health", { signal });
      if (!isHealthResponse(payload)) {
        throw new ApiError(200, "invalid_response", "The service returned an unexpected response.");
      }
      return payload;
    },
  };
}

export const api = createApiClient();
