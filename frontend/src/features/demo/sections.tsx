import type { ReactNode } from "react";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { components, urgencies } from "./models";
import type { BloodRequest, Stage, Summary } from "./models";
import { displayGroup } from "./service";

export const stageLabels: Record<Stage, string> = {
  submitted: "Awaiting verification", verified: "Hospital verified", approved: "Outreach approved",
  appointed: "Donation accepted", collected: "Collection verified", used: "Use verified",
  rejected: "Request rejected", cancelled: "Request cancelled",
};

export function Section({ title, children }: { title: string; children: ReactNode }) {
  return <Card><h2 className="mb-4 text-xl font-extrabold tracking-tight">{title}</h2>{children}</Card>;
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="text-sm leading-6 text-[#645653]">{children}</p>;
}

export function RequestSummary({ request, stage }: { request: Summary; stage: Stage }) {
  const details = [components[request.component], request.blood_group_label && displayGroup(request.blood_group_label),
    request.urgency && urgencies[request.urgency]].filter(Boolean);
  return (
    <div className="flex flex-wrap items-start justify-between gap-2">
      <div>
        <p className="font-extrabold">{request.hospital_name}</p>
        <p className="mt-1 text-sm text-[#645653]">{details.join(" · ")}</p>
      </div>
      <Badge tone={stage === "used" ? "positive" : "neutral"}>{stageLabels[stage]}</Badge>
    </div>
  );
}

export function RequestList<T extends BloodRequest>({ requests, empty, actions }: { requests: readonly T[]; empty: string; actions?: (request: T) => ReactNode }) {
  if (!requests.length) return <Empty>{empty}</Empty>;
  return (
    <ul className="divide-y divide-[#eaded8]">
      {requests.map((request) => (
        <li key={request.id} className="py-4 first:pt-0 last:pb-0">
          <RequestSummary request={request} stage={request.progress} />
          {actions?.(request)}
        </li>
      ))}
    </ul>
  );
}
