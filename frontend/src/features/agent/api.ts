import { api } from "../../lib/api/client";
import { localDemoToken } from "../demo/service";

export type CoordinatorState = {
  goal: string;
  provider: "disabled" | "scripted" | "live";
  status: "not_started" | "ready" | "running" | "approval" | "waiting_donor" | "waiting_hospital" | "complete" | "escalated" | "error";
  steps: number;
  approval: { id: string; kind: string; summary: string; status: string; expires_at: string } | null;
  events: { id: string; kind: string; summary: string; at: string; tool: string | null; result: Record<string, unknown> | null }[];
};

export function coordinatorRequest(id: string, suffix: string, options: {
  method?: "POST"; body?: object; signal?: AbortSignal; token?: string;
} = {}) {
  return api.call<CoordinatorState>(`/requests/${id}/coordinator${suffix}`, { ...options, token: options.token ?? localDemoToken("hospital") });
}
