import { useEffect, useState } from "react";
import { Button } from "../../components/ui/Button";
import { Input } from "../../components/ui/Input";
import { Select } from "../../components/ui/Select";
import { CoordinatorPanel } from "../agent/CoordinatorPanel";
import { useDemo } from "../demo/DemoProvider";
import { components } from "../demo/models";
import type { Candidate, StaffInvitation, StaffRequest } from "../demo/models";
import { Empty, RequestList, Section } from "../demo/sections";
import { displayGroup, loadCandidates } from "../demo/service";
import { useAccount } from "../auth/AccountSession";

export function HospitalPage() {
  const { data, execute, busy, retry } = useDemo();
  const hospital = data?.role === "hospital" ? data : null;
  const requests = hospital?.requests ?? [];
  const verified = requests.filter(({ status }) => status === "verified");
  const pending = requests.filter(({ status }) => status === "submitted");
  const outreach = verified.filter((item) => item.inventory_outcome === "unavailable" && !item.active_invitation
    && item.allocated_quantity < item.quantity);
  const appointments = verified.filter((item) => item.active_invitation?.status === "accepted");
  const readyToUse = verified.filter((item) => item.allocations.some((unit) => unit.state === "reserved"));
  return (
    <>
      <header><h1 className="section-title">Hospital preview</h1><p className="mt-3">Walk through verification and coordination with fictional records.</p></header>
      {hospital && <CoordinatorPanel requests={requests} onChange={retry} />}
      {hospital && <div className="grid items-start gap-4 xl:grid-cols-2">
        <Section title="Anonymous gratitude review">
          {hospital.gratitude.length ? <ul className="grid gap-4">
            {hospital.gratitude.map((item) => <li key={item.id} className="grid gap-3">
              <blockquote className="rounded-2xl bg-ripple-rose p-4 text-sm">{item.message}</blockquote>
              <div className="flex flex-wrap gap-2">
                <Button disabled={busy} onClick={() => void execute({ type: "moderateGratitude", id: item.id, decision: "approve" }, "Anonymous gratitude approved.")}>Approve gratitude</Button>
                <Button variant="secondary" disabled={busy} onClick={() => void execute({ type: "moderateGratitude", id: item.id, decision: "reject" }, "Anonymous gratitude rejected.")}>Reject gratitude</Button>
              </div>
            </li>)}
          </ul> : <Empty>There are no anonymous messages awaiting review.</Empty>}
        </Section>
        <Section title="Pending verification">
          <RequestList requests={pending} empty="There are no requests awaiting verification." actions={({ id }) => <div className="mt-3 flex flex-wrap gap-2">
            <Button disabled={busy} onClick={() => void execute({ type: "verify", id }, "Demo request verified.")}>Verify request</Button>
            <Button disabled={busy} variant="secondary" onClick={() => void execute({ type: "reject", id }, "Demo request rejected.")}>Reject request</Button>
          </div>} />
        </Section>
        <Section title="Blood inventory overview">
          <dl className="grid gap-3 sm:grid-cols-3">
            {Object.entries(components).map(([component, label]) => {
              const count = hospital.inventory.filter((unit) => unit.component === component).length;
              return <div key={component} className="rounded-xl bg-ripple-rose p-3"><dt className="text-sm">{label}</dt><dd className="mt-1 font-extrabold">{count} {count === 1 ? "unit" : "units"}</dd></div>;
            })}
          </dl>
        </Section>
        <Section title="Verified blood requests">
          <RequestList requests={requests.filter(({ status }) => status === "verified" || status === "fulfilled")} empty="Verified requests will appear here." actions={(item) => (
            <InventoryControls request={item} />
          )} />
        </Section>
        <Section title="Potential donors and outreach">
          <RequestList requests={outreach} empty="There are no requests awaiting outreach review." actions={(request) => <OutreachControls request={request} />} />
        </Section>
        <Section title="Donation appointments and collection">
          <RequestList requests={appointments} empty="There are no accepted invitations to schedule." actions={(request) => request.active_invitation && (
            <AppointmentControls request={request} invitation={request.active_invitation} />
          )} />
        </Section>
        <Section title="Blood utilization verification">
          <RequestList requests={readyToUse} empty="There are no allocated units awaiting use verification." actions={(item) => (
            <ul className="mt-3 grid gap-2">
              {item.allocations.filter((unit) => unit.state === "reserved").map((unit) => <li key={unit.id} className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-sm font-bold">{unit.trace_code}</span>
                <Button disabled={busy} onClick={() => void execute({ type: "use", id: item.id, unitId: unit.id }, "Demo utilization verified.")}>Verify use</Button>
              </li>)}
            </ul>
          )} />
        </Section>
      </div>}
    </>
  );
}

function InventoryControls({ request }: { request: StaffRequest }) {
  const { execute, busy } = useDemo();
  const open = request.status === "verified";
  const remaining = request.quantity - request.allocated_quantity;
  return (
    <div className="mt-3 grid gap-3">
      <p className="text-sm font-semibold">{request.allocated_quantity} of {request.quantity} units allocated · {request.utilized_quantity} confirmed used</p>
      {open && remaining > 0 && (request.compatible_stock.length ? (
        <form className="grid gap-2" onSubmit={(event) => {
          event.preventDefault();
          const unitId = String(new FormData(event.currentTarget).get("unit") ?? "");
          if (unitId) void execute({ type: "reserve", id: request.id, unitId }, "Stock unit reserved.");
        }}>
          <Select label="Stock unit for staff review" name="unit" required defaultValue="" options={[
            { value: "", label: "Choose a stock unit" },
            ...request.compatible_stock.map((unit) => ({ value: unit.id, label: `${unit.trace_code} · ${displayGroup(unit.blood_group_label)}` })),
          ]} />
          <Button disabled={busy} type="submit" variant="secondary" className="justify-self-start">Confirm suitability and reserve</Button>
        </form>
      ) : request.inventory_outcome !== "unavailable" ? (
        <Button disabled={busy} variant="secondary" className="justify-self-start" onClick={() => void execute({ type: "shortage", id: request.id }, "Inventory shortage recorded.")}>Record inventory shortage</Button>
      ) : <p className="text-sm text-ripple-muted">Inventory shortage recorded.</p>)}
      {open && request.allocations.filter((unit) => unit.state === "reserved" && !unit.donation_id).map((unit) => (
        <div key={unit.id} className="flex flex-wrap items-center justify-between gap-2">
          <span className="text-sm">{unit.trace_code} reserved</span>
          <Button disabled={busy} variant="secondary" onClick={() => void execute({ type: "release", id: request.id, unitId: unit.id }, "Stock reservation released.")}>Release unit</Button>
        </div>
      ))}
    </div>
  );
}

function OutreachControls({ request }: { request: StaffRequest }) {
  const { token } = useAccount();
  const { execute, busy } = useDemo();
  const [candidates, setCandidates] = useState<Candidate[] | null>(null);
  const [error, setError] = useState("");
  const [review, setReview] = useState(0);
  const plan = request.active_plan;
  useEffect(() => {
    const controller = new AbortController();
    if (!review || plan) return;
    void loadCandidates(request.id, controller.signal, token).then(
      (items) => { if (!controller.signal.aborted) setCandidates(items); },
      (reason: unknown) => { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : "Could not load candidates."); },
    );
    return () => controller.abort();
  }, [request.id, request.updated_at, plan, review]);

  if (plan) {
    return (
      <div className="mt-3 grid gap-3">
        <p className="text-sm font-bold">In app invitation for {plan.donor_name} · {plan.donor_location}</p>
        {plan.status === "approved" ? <Button disabled={busy} className="justify-self-start" onClick={() => {
          setReview(0);
          void execute({ type: "dispatch", id: plan.id }, "Demo invitation sent to the donor.");
        }}>Send in app invitation</Button> : <div className="flex flex-wrap gap-2">
          <Button disabled={busy} onClick={() => void execute({ type: "approve", id: plan.id }, "Demo outreach approved.")}>Approve demo outreach</Button>
          <Button disabled={busy} variant="secondary" onClick={() => void execute({ type: "rejectPlan", id: plan.id }, "Demo outreach plan rejected.")}>Reject outreach plan</Button>
        </div>}
      </div>
    );
  }

  return (
    <div className="mt-3 grid gap-3">
      <Button disabled={busy} variant="secondary" className="justify-self-start" onClick={() => {
        setError("");
        setCandidates(null);
        setReview((value) => value + 1);
      }}>Review donor candidates</Button>
      {review > 0 && !candidates && !error && <p role="status" className="text-sm">Checking demo candidates</p>}
      {error && <p role="alert" className="text-sm text-ripple-red">{error}</p>}
      {candidates && (candidates.length ? <>
        <ul className="grid gap-2 text-sm">{candidates.map((donor) => <li key={donor.id}>
          {donor.name} · {donor.location} · {displayGroup(donor.blood_group_label)} · {donor.exact_group ? "Same blood group" : "Potential match"}
        </li>)}</ul>
        <p className="text-sm text-ripple-muted">Staff confirm suitability. Outreach goes to the first available candidate after approval.</p>
        <Button disabled={busy} variant="secondary" className="justify-self-start" onClick={() => void execute({ type: "plan", id: request.id }, "Demo outreach plan ready for review.")}>Prepare outreach plan</Button>
      </> : <Empty>There are no remaining demo donors in this area.</Empty>)}
    </div>
  );
}

const formatAppointment = new Intl.DateTimeFormat("sv-SE", { dateStyle: "short", timeStyle: "short", timeZone: "Asia/Karachi" });

function AppointmentControls({ request, invitation }: { request: StaffRequest; invitation: StaffInvitation }) {
  const { execute, busy } = useDemo();
  const appointment = invitation.appointment ? formatAppointment.format(new Date(invitation.appointment)).replace(" ", "T") : "";
  return (
    <div className="mt-3 grid gap-3">
      <form className="grid gap-3" onSubmit={(event) => {
        event.preventDefault();
        const time = String(new FormData(event.currentTarget).get("appointment") ?? "");
        if (time) void execute({ type: "schedule", id: invitation.id, appointment: new Date(time + "+05:00").toISOString() }, "Demo appointment saved.");
      }}>
        <Input key={invitation.appointment} label="Appointment time (PKT)" name="appointment" type="datetime-local" defaultValue={appointment} required />
        <Button type="submit" disabled={busy} variant="secondary" className="justify-self-start">Save appointment</Button>
      </form>
      {invitation.appointment && (
        <div className="flex flex-wrap gap-2">
          {invitation.eligibility === "eligible" ? <p className="my-2 text-sm font-semibold text-[#365743]">Staff eligibility confirmed.</p> :
            <Button disabled={busy} variant="secondary" onClick={() => void execute({ type: "eligible", id: invitation.id }, "Staff eligibility confirmed.")}>Confirm staff eligibility</Button>}
          <Button disabled={busy} variant="secondary" onClick={() => void execute({ type: "ineligible", id: invitation.id }, "Invitation closed after staff screening.")}>Mark ineligible</Button>
        </div>
      )}
      {invitation.eligibility === "eligible" && <form className="grid gap-3" onSubmit={(event) => {
        event.preventDefault();
        const traceCode = String(new FormData(event.currentTarget).get("traceCode") ?? "").trim();
        if (traceCode) void execute({ type: "collect", id: request.id, invitationId: invitation.id, traceCode }, "Demo collection verified.");
      }}>
        <Input label="Component trace code" name="traceCode" required minLength={3} maxLength={40} pattern="[A-Za-z0-9][A-Za-z0-9_\x2d]{2,39}" />
        <Button type="submit" disabled={busy} className="justify-self-start">Confirm suitability and verify collection</Button>
      </form>}
    </div>
  );
}
