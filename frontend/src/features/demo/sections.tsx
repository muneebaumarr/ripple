import type { ReactNode } from "react";
import { Badge } from "../../components/ui/Badge";
import { Card } from "../../components/ui/Card";
import { hospitals } from "./fixtures";
import { components, urgencies } from "./models";
import type { DemoRequest, Stage } from "./models";

export const stageLabels: Record<Stage, string> = {
  submitted: "Awaiting verification",
  verified: "Hospital verified",
  approved: "Outreach approved",
  appointed: "Donation accepted",
  collected: "Collection verified",
  used: "Use verified",
};

export function Section({ title, children }: { title: string; children: ReactNode }) {
  return <Card><h2 className="mb-4 text-xl font-extrabold tracking-tight">{title}</h2>{children}</Card>;
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="text-sm leading-6 text-[#645653]">{children}</p>;
}

export function hospitalName(id: string) {
  return hospitals.find((hospital) => hospital.id === id)?.name ?? "Demo hospital";
}

export function RequestSummary({ request }: { request: DemoRequest }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-2">
      <div>
        <p className="font-extrabold">{hospitalName(request.hospitalId)}</p>
        <p className="mt-1 text-sm text-[#645653]">{components[request.component]} · {request.bloodGroup} · {urgencies[request.urgency]}</p>
      </div>
      <Badge tone={request.stage === "used" ? "positive" : "neutral"}>{request.declined ? "Invitation declined" : stageLabels[request.stage]}</Badge>
    </div>
  );
}

export function RequestList({ requests, empty, actions }: { requests: readonly DemoRequest[]; empty: string; actions?: (request: DemoRequest) => ReactNode }) {
  if (!requests.length) return <Empty>{empty}</Empty>;
  return (
    <ul className="divide-y divide-[#eaded8]">
      {requests.map((request) => (
        <li key={request.id} className="py-4 first:pt-0 last:pb-0">
          <RequestSummary request={request} />
          {actions?.(request)}
        </li>
      ))}
    </ul>
  );
}
