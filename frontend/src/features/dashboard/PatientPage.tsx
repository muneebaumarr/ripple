import { useState } from "react";
import type { FormEvent } from "react";
import { Button } from "../../components/ui/Button";
import { Input } from "../../components/ui/Input";
import { Select } from "../../components/ui/Select";
import { useDemo } from "../demo/DemoProvider";
import { bloodGroups, components, gratitudeChoices, urgencies } from "../demo/models";
import type { Stage } from "../demo/models";
import { RequestList, Section } from "../demo/sections";
import { parseRequest } from "../demo/service";

const timeline: { stage: Stage; label: string }[] = [
  { stage: "submitted", label: "Request submitted" },
  { stage: "verified", label: "Hospital verified" },
  { stage: "approved", label: "Outreach approved" },
  { stage: "appointed", label: "Donor accepted" },
  { stage: "collected", label: "Collection verified" },
  { stage: "used", label: "Use verified" },
];
const options = (items: Record<string, string>) => Object.entries(items).map(([value, label]) => ({ value, label }));
const prompt = (label: string) => ({ value: "", label });

export function PatientPage() {
  const { data, execute, busy } = useDemo();
  const patient = data?.role === "patient" ? data : null;
  const hospitals = patient?.hospitals ?? [];
  const [error, setError] = useState("");
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const form = event.currentTarget;
    const input = parseRequest(new FormData(form), hospitals);
    if (!input) { setError("Choose a hospital, blood group, component, quantity and urgency."); return; }
    if (await execute({ type: "create", input }, "Your demo request was sent for hospital review.")) form.reset();
  }
  return (
    <>
      <header><h1 className="section-title">Patient and family view</h1><p className="mt-3">Send a demo request and follow each hospital update.</p></header>
      <div className="grid items-start gap-4 xl:grid-cols-[1fr_1.3fr]">
        <Section title="Create a blood request">
          <form className="grid gap-4" onSubmit={submit}>
            <Select label="Hospital" name="hospitalId" required defaultValue="" options={[prompt("Choose a hospital"), ...hospitals.map(({ id, name, area }) => ({ value: id, label: `${name} · ${area}` }))]} />
            <Select label="Blood group" name="bloodGroup" required defaultValue="" options={[prompt("Choose a blood group"), ...bloodGroups.map((label) => ({ value: label, label }))]} />
            <Select label="Blood component" name="component" required defaultValue="" options={[prompt("Choose a component"), ...options(components)]} />
            <Input label="Number of units" name="quantity" type="number" min={1} max={20} step={1} defaultValue={1} required />
            <Select label="Request urgency" name="urgency" required defaultValue="" options={[prompt("Choose urgency"), ...options(urgencies)]} />
            {error && <p role="alert" className="text-sm text-ripple-red">{error}</p>}
            <Button type="submit" disabled={!patient || busy} className="justify-self-start">Submit demo request</Button>
          </form>
        </Section>
        {patient && <Section title="Your requests">
          <RequestList requests={patient.requests} empty="Your requests will appear here." actions={(request) => {
            const steps = request.outreach_started ? timeline : timeline.filter(
              ({ stage }) => stage === "submitted" || stage === "verified" || stage === "used",
            );
            const current = steps.findIndex(({ stage }) => stage === request.progress);
            return (
              <>
                <p className="mt-3 text-sm font-semibold">{request.utilized_quantity} of {request.quantity} units confirmed used</p>
                {current >= 0 && <ol aria-label="Request progress" className="my-4 grid gap-2 border-l-2 border-ripple-rose pl-4 text-sm">
                  {steps.map(({ stage, label }, index) => <li key={stage} aria-current={index === current ? "step" : undefined} className={index <= current ? "font-bold text-[#365743]" : "text-[#645653]"}>{label}{index === current ? " · Current step" : ""}</li>)}
                </ol>}
                {request.gratitude_shared && <p className="text-sm text-[#365743]">Anonymous gratitude shared.</p>}
                {request.gratitude_pending && <p className="text-sm text-ripple-muted">Your anonymous thank you is awaiting hospital review.</p>}
                {request.gratitude_rejected && <p className="text-sm text-ripple-muted">The hospital did not approve your thank you for sharing.</p>}
                {request.gratitude_available && (
                  <form className="grid gap-3" onSubmit={(event) => {
                    event.preventDefault();
                    const template = new FormData(event.currentTarget).get("gratitude");
                    if (template === "kindness" || template === "showing_up") {
                      void execute({ type: "gratitude", id: request.id, template }, "Your anonymous thank you was submitted for hospital review.");
                    }
                  }}>
                    <Select label="Anonymous thank you" name="gratitude" options={options(gratitudeChoices)} />
                    <Button type="submit" disabled={busy} variant="secondary" className="justify-self-start">Send thank you</Button>
                  </form>
                )}
                {request.status === "submitted" && <Button disabled={busy} variant="secondary" onClick={() => void execute({ type: "cancel", id: request.id }, "Demo request cancelled.")}>Cancel request</Button>}
              </>
            );
          }} />
        </Section>}
      </div>
    </>
  );
}
