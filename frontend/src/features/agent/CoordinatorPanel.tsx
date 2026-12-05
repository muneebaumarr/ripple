import { useEffect, useRef, useState } from "react";
import { ClipboardCheck } from "lucide-react";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { Select } from "../../components/ui/Select";
import { Empty, Section } from "../demo/sections";
import { components } from "../demo/models";
import type { StaffRequest } from "../demo/models";
import { coordinatorRequest } from "./api";
import type { CoordinatorState } from "./api";
import { useAccount } from "../auth/AccountSession";

const statusLabels: Record<CoordinatorState["status"], string> = {
  not_started: "Ready to start", ready: "Ready to resume", running: "Working",
  approval: "Waiting for hospital approval", waiting_donor: "Waiting for donor response",
  waiting_hospital: "Waiting for hospital confirmation", complete: "Complete",
  escalated: "Hospital review needed", error: "Coordinator needs attention",
};

function toolLabel(value: string) {
  const words = value.replaceAll("_", " ");
  return words[0]?.toUpperCase() + words.slice(1);
}

export function CoordinatorPanel({ requests, onChange }: { requests: StaffRequest[]; onChange: () => void }) {
  const { token } = useAccount();
  const eligible = requests.filter(({ status }) => status === "verified" || status === "fulfilled");
  const [selected, setSelected] = useState("");
  const [state, setState] = useState<CoordinatorState | null>(null);
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);
  const running = useRef(false);
  const id = eligible.some((item) => item.id === selected) ? selected : "";
  const selectedRef = useRef(id);

  useEffect(() => {
    selectedRef.current = id;
    if (!id || busy) return;
    const controller = new AbortController();
    async function refresh() {
      try {
        const data = await coordinatorRequest(id, "", { signal: controller.signal, token });
        if (!controller.signal.aborted) {
          setState(data);
          setProblem("");
        }
      } catch (error) {
        if (!controller.signal.aborted) setProblem(error instanceof Error ? error.message : "The coordinator could not load.");
      }
    }
    void refresh();
    const timer = window.setInterval(() => void refresh(), 5000);
    return () => { controller.abort(); window.clearInterval(timer); };
  }, [id, busy, token]);

  async function run(action: "advance" | "approve" | "reject") {
    if (!id || running.current) return;
    const approval = state?.approval;
    if (action !== "advance" && !approval) return;
    running.current = true;
    setBusy(true);
    setProblem("");
    try {
      const next = action === "advance"
        ? await coordinatorRequest(id, "/advance", { method: "POST", token })
        : await coordinatorRequest(id, `/actions/${approval!.id}/decision`, { method: "POST", body: { decision: action }, token });
      if (selectedRef.current === id) setState(next);
      onChange();
    } catch (error) {
      if (selectedRef.current === id) setProblem(error instanceof Error ? error.message : "The coordinator could not continue.");
    } finally {
      running.current = false;
      setBusy(false);
    }
  }

  const approval = state?.approval;
  const canRun = state && state.provider !== "disabled"
    && !["approval", "running", "complete", "escalated", "waiting_donor"].includes(state.status);

  return (
    <Section title="Ripple AI Coordinator">
      <div className="grid gap-4">
        <div className="flex items-center gap-3 text-sm text-ripple-muted">
          <span className="ripple-icon" aria-hidden="true"><ClipboardCheck size={21} /></span>
          <p>Review a verified request and approve proposed actions as hospital staff.</p>
        </div>
        {eligible.length ? <Select label="Verified request to coordinate" name="coordinatorRequest" value={id} disabled={busy}
          onChange={(event) => { setSelected(event.target.value); setState(null); setProblem(""); }} options={[
            { value: "", label: "Choose a verified request" },
            ...eligible.map((item) => ({ value: item.id, label: `${item.hospital_name} · ${components[item.component]} · ${item.quantity} ${item.quantity === 1 ? "unit" : "units"} · ${item.id.slice(0, 8)}` })),
          ]} /> : <Empty>Verify a request before starting coordination.</Empty>}
        {problem && <p role="alert" className="text-sm font-semibold text-ripple-red">{problem}</p>}
        {id && !state && !problem && <p role="status" className="text-sm">Loading coordinator records</p>}
        {state && id && (
          <>
            <div className="flex flex-wrap gap-2" role="status">
              <Badge>{busy ? "Working" : statusLabels[state.status]}</Badge>
              <Badge tone={state.provider === "live" ? "positive" : "neutral"}>
                {state.provider === "scripted" ? "Scripted rehearsal" : state.provider === "live" ? "Live model configured" : "Model provider unavailable"}
              </Badge>
            </div>
            <div><h3 className="text-sm font-extrabold">Current goal</h3><p className="mt-1 text-sm leading-6">{state.goal}</p></div>
            {approval && <div className="grid gap-3 rounded-2xl bg-ripple-rose p-4">
              <h3 className="font-extrabold">{approval.status === "pending" ? "Pending hospital approval" : "Approved action"}</h3>
              <p className="text-sm">{approval.summary}</p>
              <p className="text-xs text-ripple-muted">Approval expires at <time dateTime={approval.expires_at}>{new Date(approval.expires_at).toLocaleTimeString()}</time>.</p>
              {approval.status === "pending" && <div className="flex flex-wrap gap-2">
                <Button disabled={busy} onClick={() => void run("approve")}>Approve proposed action</Button>
                <Button disabled={busy} variant="secondary" onClick={() => void run("reject")}>Reject proposed action</Button>
              </div>}
            </div>}
            {canRun && <Button disabled={busy} onClick={() => void run("advance")} className="justify-self-start">
              {state.status === "not_started" ? "Start coordination" : "Resume coordination"}
            </Button>}
            {state.events.length > 0 && <div>
              <h3 className="mb-3 text-sm font-extrabold">Coordination activity</h3>
              <ol className="grid gap-3 border-l-2 border-ripple-rose pl-4">
                {[...state.events].reverse().map((event) => <li key={event.id} className="min-w-0 text-sm">
                  <p className="font-bold">{toolLabel(event.kind)}{event.tool ? ` · ${toolLabel(event.tool)}` : ""}</p>
                  <p className="text-ripple-muted">{event.summary}</p>
                  {event.result && <details className="mt-1">
                    <summary className="cursor-pointer font-semibold text-ripple-red">View recorded result</summary>
                    <pre className="mt-2 whitespace-pre-wrap break-all rounded-xl bg-ripple-white p-3 text-xs">{JSON.stringify(event.result, null, 2)}</pre>
                  </details>}
                </li>)}
              </ol>
            </div>}
          </>
        )}
      </div>
    </Section>
  );
}
