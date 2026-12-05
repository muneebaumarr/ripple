import { useState } from "react";
import type { FormEvent } from "react";
import { Button } from "../../components/ui/Button";
import { Select } from "../../components/ui/Select";
import { useDemo } from "../demo/DemoProvider";
import { gratitudeTemplates, hospitals } from "../demo/fixtures";
import { bloodGroups, components, urgencies } from "../demo/models";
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
  const { data, execute } = useDemo();
  const [error, setError] = useState("");
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    const form = event.currentTarget;
    const input = parseRequest(new FormData(form));
    if (!input) { setError("Choose a hospital, blood group, component and urgency."); return; }
    if (execute({ type: "create", input }, "Your demo request was sent for hospital review.")) form.reset();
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
            <Select label="Request urgency" name="urgency" required defaultValue="" options={[prompt("Choose urgency"), ...options(urgencies)]} />
            {error && <p role="alert" className="text-sm text-ripple-red">{error}</p>}
            <Button type="submit" disabled={!data} className="justify-self-start">Submit demo request</Button>
          </form>
        </Section>
        {data && <Section title="Your requests">
          <RequestList requests={data.requests.filter((request) => request.owned)} empty="Your requests will appear here." actions={(request) => {
            const current = timeline.findIndex(({ stage }) => stage === request.stage);
            return (
              <>
                <ol aria-label="Request progress" className="my-4 grid gap-2 border-l-2 border-ripple-rose pl-4 text-sm">
                  {timeline.map(({ stage, label }, index) => <li key={stage} aria-current={index === current ? "step" : undefined} className={index <= current ? "font-bold text-[#365743]" : "text-[#645653]"}>{label}{index === current ? " · Current step" : ""}</li>)}
                </ol>
                {request.stage === "used" && (request.gratitude ? <p className="text-sm text-[#365743]">Anonymous gratitude shared.</p> : (
                  <form className="grid gap-3" onSubmit={(event) => {
                    event.preventDefault();
                    const template = String(new FormData(event.currentTarget).get("gratitude") ?? "");
                    execute({ type: "gratitude", id: request.id, template }, "Your anonymous thank you was shared in the demo.");
                  }}>
                    <Select label="Anonymous thank you" name="gratitude" options={gratitudeTemplates.map((label) => ({ value: label, label }))} />
                    <Button type="submit" variant="secondary" className="justify-self-start">Send thank you</Button>
                  </form>
                ))}
              </>
            );
          }} />
        </Section>}
      </div>
    </>
  );
}
