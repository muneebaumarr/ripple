import { Button } from "../../components/ui/Button";
import { Input } from "../../components/ui/Input";
import { useDemo } from "../demo/DemoProvider";
import { inventory } from "../demo/fixtures";
import { RequestList, Section } from "../demo/sections";

export function HospitalPage() {
  const { data, execute } = useDemo();
  const requests = data?.requests ?? [];
  return (
    <>
      <header><h1 className="section-title">Hospital preview</h1><p className="mt-3">Walk through verification and coordination with fictional records.</p></header>
      {data && <div className="grid items-start gap-4 xl:grid-cols-2">
        <Section title="Pending verification">
          <RequestList requests={requests.filter(({ stage }) => stage === "submitted")} empty="There are no requests awaiting verification." actions={({ id }) => <Button className="mt-3" onClick={() => execute({ type: "verify", id }, "Demo request verified.")}>Verify request</Button>} />
        </Section>
        <Section title="Blood inventory overview">
          <dl className="grid gap-3 sm:grid-cols-3">
            {inventory.map(({ component, available }) => <div key={component} className="rounded-xl bg-ripple-rose p-3"><dt className="text-sm">{component}</dt><dd className="mt-1 font-extrabold">{available} units</dd></div>)}
          </dl>
        </Section>
        <Section title="Verified blood requests">
          <RequestList requests={requests.filter(({ stage }) => stage !== "submitted")} empty="Verified requests will appear here." />
        </Section>
        <Section title="Potential donors and outreach">
          <RequestList requests={requests.filter(({ stage }) => stage === "verified")} empty="There are no requests awaiting outreach review." actions={({ id }) => (
            <div className="mt-3">
              <p className="mb-2 text-sm">{data.donor.available && data.donor.consent ? `${data.donor.name} · ${data.donor.location} · Available for a demo invitation. Staff confirm suitability.` : "The fictional donor is currently unavailable."}</p>
              <Button variant="secondary" disabled={!data.donor.available || !data.donor.consent} onClick={() => execute({ type: "approve", id }, "Demo outreach approved. The invitation is visible in the donor view.")}>Approve demo outreach</Button>
            </div>
          )} />
        </Section>
        <Section title="Donation appointments and collection">
          <RequestList requests={requests.filter(({ stage }) => stage === "appointed")} empty="There are no accepted invitations to schedule." actions={(request) => (
            <>
              <form className="mt-3 grid gap-3" onSubmit={(event) => {
                event.preventDefault();
                const appointment = String(new FormData(event.currentTarget).get("appointment") ?? "").trim();
                execute({ type: "schedule", id: request.id, appointment }, "Demo appointment saved.");
              }}>
                <Input key={request.appointment} label="Appointment time" name="appointment" defaultValue={request.appointment} placeholder="Example: Saturday at 10:00 AM" required maxLength={80} />
                <Button type="submit" variant="secondary" className="justify-self-start">Save appointment</Button>
              </form>
              <Button className="mt-3" disabled={!request.appointment} onClick={() => execute({ type: "collect", id: request.id }, "Demo collection verified.")}>Verify collection</Button>
            </>
          )} />
        </Section>
        <Section title="Blood utilization verification">
          <RequestList requests={requests.filter(({ stage }) => stage === "collected")} empty="There are no collected donations awaiting use verification." actions={({ id }) => <Button className="mt-3" onClick={() => execute({ type: "use", id }, "Demo utilization verified. Impact is now visible to the donor.")}>Verify use</Button>} />
        </Section>
      </div>}
    </>
  );
}
