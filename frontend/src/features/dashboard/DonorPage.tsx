import { Link } from "react-router";
import { ArrowRight, CalendarHeart, Droplet, Gift, Heart, MapPin, Quote } from "lucide-react";
import { Button } from "../../components/ui/Button";
import { useDemo } from "../demo/DemoProvider";
import { Select } from "../../components/ui/Select";
import { Empty, RequestSummary, Section } from "../demo/sections";
import { AppreciationCertificate } from "./AppreciationCertificate";
import { localDemo } from "../auth/AccountSession";
import { DonorOnboarding } from "../auth/DonorOnboarding";

const displayDate = new Intl.DateTimeFormat("en", { dateStyle: "medium", timeZone: "Asia/Karachi" });
const displayAppointment = new Intl.DateTimeFormat("en", { dateStyle: "medium", timeStyle: "short", timeZone: "Asia/Karachi" });
const milestoneCopy = {
  accepted: "Invitation accepted", appointment: "Appointment scheduled", collection: "Donation completed",
  allocation: "Component allocated", utilization: "Blood use verified by the hospital",
};

export function DonorPage() {
  const { data, execute, busy, donorActor, selectDonor, needsProfile } = useDemo();
  const dashboard = data?.role === "donor" ? data : null;
  const donor = dashboard?.donor;
  const invitations = dashboard?.invitations.filter((item) => item.status === "pending") ?? [];
  const appointments = dashboard?.invitations.filter((item) => item.status === "accepted" && !item.collected) ?? [];
  const history = dashboard?.history ?? [];
  const impact = dashboard?.impact ?? [];
  return (
    <>
      <header className="relative overflow-hidden rounded-[2rem] bg-ripple-rose p-6 sm:p-8">
        <div className="pointer-events-none absolute -right-16 -top-18 size-68 rounded-full border-[22px] border-[#eac0b7]/40" aria-hidden="true" />
        <div className="relative max-w-lg">
        <p className="mb-2 text-sm font-bold text-ripple-muted">{donor ? `Hi, ${donor.name}` : "Donor view"}</p>
        <h1 className="section-title text-ripple-ink">Your kindness can help someone today.</h1>
        <p className="mt-3 text-ripple-muted">You can make a difference. Give hope when you are ready.</p>
        {donor && <label className="mt-5 inline-flex items-center gap-3 rounded-full bg-white px-4 py-3 text-sm font-bold">
          <input type="checkbox" role="switch" disabled={busy} className="size-4 accent-ripple-red" checked={donor.available} onChange={(event) => void execute({ type: "available", value: event.target.checked }, event.target.checked ? "Availability turned on." : "Availability paused.")} />
          Donate when you are ready
        </label>}
        </div>
      </header>
      {needsProfile && <Section title="Your donor profile"><DonorOnboarding edit={false} /></Section>}
      {dashboard && <>
        <a href="#nearby-requests" className="flex scroll-mt-4 items-center gap-3 rounded-3xl bg-ripple-red px-4 py-4 text-white hover:bg-[#84232b] sm:px-6">
          <span className="ripple-icon" aria-hidden="true"><MapPin size={22} /></span>
          <span className="min-w-0 flex-1"><span className="block font-extrabold">Nearby blood requests</span><span className="block text-sm">{invitations.length} {invitations.length === 1 ? "demo invitation" : "demo invitations"} in {dashboard.donor.location}</span></span>
          <ArrowRight size={20} className="shrink-0" aria-hidden="true" />
        </a>
        <nav aria-label="Donation shortcuts" className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {[
            { href: "#nearby-requests", label: "Donate blood", icon: Droplet },
            { href: "#my-donations", label: "My donations", icon: CalendarHeart },
            { href: "#my-impact", label: "My impact", icon: Heart },
            { href: "#recognition", label: "Recognition", icon: Gift },
          ].map(({ href, label, icon: Icon }) => <a key={href} href={href} className="grid justify-items-center gap-2 rounded-2xl border border-ripple-rose bg-white px-2 py-3 text-center text-sm font-bold hover:bg-ripple-rose"><span className="ripple-icon"><Icon size={21} aria-hidden="true" /></span>{label}</a>)}
        </nav>
      </>}
      {dashboard && <div className="grid gap-4 xl:grid-cols-2">
        <div id="nearby-requests" className="scroll-mt-5"><Section title={`Verified requests near ${dashboard.donor.location}`}>
          {invitations.length ? <ul className="grid gap-4">{invitations.map((request) => <li key={request.id}>
            <RequestSummary request={request} stage="approved" />
            <div className="mt-3 flex flex-wrap gap-2">
              <Button disabled={busy || !donor?.available || !donor.consent || !donor.readyForScreening} onClick={() => void execute({ type: "accept", id: request.id }, "Invitation accepted. The hospital can arrange your appointment.")}>Accept invitation</Button>
              <Button disabled={busy} variant="secondary" onClick={() => void execute({ type: "decline", id: request.id }, "Invitation declined.")}>Decline</Button>
            </div>
          </li>)}</ul> : <Empty>There are no invitations awaiting your response.</Empty>}
        </Section></div>
        <Section title="Donation appointments">
          {appointments.length ? <ul className="grid gap-4">{appointments.map((request) => <li key={request.id}>
            <RequestSummary request={request} stage="appointed" />
            <p className="mt-2 text-sm">{request.appointment ? displayAppointment.format(new Date(request.appointment)) + " PKT" : "The hospital will choose a time."}</p>
          </li>)}</ul> : <Empty>You have no upcoming appointments.</Empty>}
        </Section>
        <div id="my-donations" className="scroll-mt-5"><Section title="Your donation journey">
          {dashboard.journeys.length ? <ul className="grid gap-5">{dashboard.journeys.map((journey) => <li key={journey.id}>
            <p className="font-extrabold">{journey.hospital_name}</p>
            <ol className="mt-3 grid gap-3 border-l-2 border-ripple-rose pl-4" aria-label="Donation milestones">
              {journey.milestones.map((milestone) => <li key={milestone.kind}>
                <p className="text-sm font-semibold">{milestoneCopy[milestone.kind]}</p>
                <time className="text-xs text-ripple-muted" dateTime={milestone.at}>{displayAppointment.format(new Date(milestone.at))} PKT</time>
                {milestone.appointment_at && <p className="text-sm">Visit: {displayAppointment.format(new Date(milestone.appointment_at))} PKT</p>}
              </li>)}
            </ol>
            {journey.certificate && <AppreciationCertificate certificate={journey.certificate} />}
          </li>)}</ul> : <Empty>Your journey begins when you accept an invitation.</Empty>}
        </Section></div>
        <div id="my-impact" className="scroll-mt-5"><Section title="Your impact">
          <p className="mb-5 text-sm text-ripple-muted">See where your kindness went.</p>
          {impact.length ? <ol aria-label="Verified impact notifications" aria-live="polite" className="grid gap-4 border-l-2 border-ripple-rose pl-4">
            {impact.map((request) => <li key={request.id}>
              <time dateTime={request.verified_at} className="text-xs font-bold text-[#365743]">{displayDate.format(new Date(request.verified_at))}</time>
              <RequestSummary request={request} stage="used" />
              <p className="mt-3 flex items-center gap-2 text-sm font-semibold text-ripple-ink"><Heart size={16} aria-hidden="true" /> Blood use verified by the hospital</p>
            </li>)}
          </ol> : <Empty>Impact appears when a hospital confirms use.</Empty>}
        </Section></div>
        <Section title="Anonymous gratitude inbox">
          {impact.some((entry) => entry.gratitude) ? <ul className="grid gap-4">
            {impact.filter((entry) => entry.gratitude).map((entry) => <li key={entry.id}><blockquote className="rounded-2xl bg-ripple-rose p-4 text-sm leading-6"><Quote size={20} className="mb-1 text-ripple-red" aria-hidden="true" /><p>{entry.gratitude}</p><footer className="mt-1 text-ripple-muted">A grateful recipient · Fictional demo message</footer></blockquote></li>)}
          </ul> : <Empty>Hospital-approved thank you messages will appear here.</Empty>}
        </Section>
        <Section title="Community impact">
          {dashboard.community.fictional_demo && <p className="mb-4 text-sm text-ripple-muted">Calculated from fictional demonstration records.</p>}
          <dl className="grid grid-cols-2 gap-3">
            {([
              ["Registered donors", dashboard.community.registered_donors], ["Verified donations", dashboard.community.verified_donations],
              ["Fulfilled blood requests", dashboard.community.fulfilled_requests], ["Verified component utilization", dashboard.community.verified_utilizations],
            ] as const).map(([label, value]) => <div key={label} className="rounded-xl bg-ripple-rose p-3"><dt className="text-sm">{label}</dt><dd className="mt-1 font-extrabold">{value}</dd></div>)}
          </dl>
        </Section>
        <div id="recognition" className="scroll-mt-5"><Section title="Recognition and service records">
          <p className="text-sm leading-7">Recognition {donor?.recognition ? "requested" : "off"} · Service record {donor?.serviceRecord ? "requested" : "off"}</p>
          {donor?.recognition && impact.length > 0 && <p className="mt-2 text-sm font-semibold text-[#365743]">Thank you for giving your time to the community.</p>}
          {donor?.serviceRecord && <p className="mt-2 text-sm">Demo record · {history.length} verified {history.length === 1 ? "collection" : "collections"}.</p>}
          <p className="mt-3 text-sm text-ripple-muted">Recognition is private to your donor dashboard. Certificates are shared only when you choose to share a downloaded copy.</p>
          <Link to="/register?role=donor&edit=true" className="mt-3 inline-block text-sm font-bold text-ripple-red underline">Update privacy and recognition preferences</Link>
        </Section></div>
      </div>}
      {dashboard && <section className="grid overflow-hidden rounded-[2rem] bg-[#f5e5dd] sm:grid-cols-2">
        <div className="self-center p-6 sm:p-8">
          <h2 className="section-title text-ripple-ink">A stronger, healthier community through people like you.</h2>
          <Link to="/#how" reloadDocument className="mt-4 inline-flex items-center gap-2 text-sm font-bold text-ripple-red underline">See how Ripple works <ArrowRight size={16} aria-hidden="true" /></Link>
        </div>
        <img src="/images/community-donation.jpg" alt="" width={1536} height={1024} loading="lazy" decoding="async" className="h-48 w-full object-cover sm:h-full" />
      </section>}
      {localDemo && <div className="max-w-xs">
        <Select label="Fictional donor view" value={donorActor} disabled={busy} onChange={(event) => selectDonor(event.target.value === "bilal" ? "bilal" : "amina")} options={[
          { value: "amina", label: "Amina" }, { value: "bilal", label: "Bilal" },
        ]} />
      </div>}
    </>
  );
}
