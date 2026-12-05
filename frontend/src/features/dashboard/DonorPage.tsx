import { Link } from "react-router";
import { ArrowRight, CalendarHeart, Check, Droplet, Gift, Heart, MapPin, Quote } from "lucide-react";
import { Button } from "../../components/ui/Button";
import { useDemo } from "../demo/DemoProvider";
import { hospitals } from "../demo/fixtures";
import { Empty, RequestList, RequestSummary, Section } from "../demo/sections";

const displayDate = new Intl.DateTimeFormat("en", { dateStyle: "medium", timeZone: "Asia/Karachi" });

export function DonorPage() {
  const { data, execute } = useDemo();
  const donor = data?.donor;
  const requests = data?.requests ?? [];
  const localHospitals = hospitals.filter(({ area }) => area.toLowerCase() === donor?.location.toLowerCase());
  const invitations = requests.filter((request) => request.stage === "approved" && !request.declined && localHospitals.some(({ id }) => id === request.hospitalId));
  const appointments = requests.filter((request) => request.stage === "appointed");
  const history = requests.filter((request) => request.stage === "collected" || request.stage === "used");
  const impact = history.filter((request) => request.usedAt).sort((first, second) => (second.usedAt ?? "").localeCompare(first.usedAt ?? ""));
  return (
    <>
      <header className="relative overflow-hidden rounded-[2rem] bg-ripple-rose p-6 sm:p-8">
        <div className="pointer-events-none absolute -right-16 -top-18 size-68 rounded-full border-[22px] border-[#eac0b7]/40" aria-hidden="true" />
        <div className="relative max-w-lg">
        <p className="mb-2 text-sm font-bold text-ripple-muted">{donor ? `Hi, ${donor.name}` : "Donor view"}</p>
        <h1 className="section-title text-ripple-ink">Your kindness can help someone today.</h1>
        <p className="mt-3 text-ripple-muted">You can make a difference. Give hope when you are ready.</p>
        {donor && <label className="mt-5 inline-flex items-center gap-3 rounded-full bg-white px-4 py-3 text-sm font-bold">
          <input type="checkbox" role="switch" className="size-4 accent-ripple-red" checked={donor.available} onChange={(event) => execute({ type: "available", value: event.target.checked }, event.target.checked ? "Availability turned on." : "Availability paused.")} />
          Donate when you are ready
        </label>}
        </div>
      </header>
      {data && <>
        <a href="#nearby-requests" className="flex scroll-mt-4 items-center gap-3 rounded-3xl bg-ripple-red px-4 py-4 text-white hover:bg-[#84232b] sm:px-6">
          <span className="ripple-icon" aria-hidden="true"><MapPin size={22} /></span>
          <span className="min-w-0 flex-1"><span className="block font-extrabold">Nearby blood requests</span><span className="block text-sm">{invitations.length} {invitations.length === 1 ? "demo invitation" : "demo invitations"} in {data.donor.location}</span></span>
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
      {data && <div className="grid gap-4 xl:grid-cols-2">
        <div id="nearby-requests" className="scroll-mt-5"><Section title={`Verified requests near ${data.donor.location}`}>
          <RequestList requests={invitations} empty="There are no invitations awaiting your response." actions={(request) => (
            <div className="mt-3 flex flex-wrap gap-2">
              <Button disabled={!donor?.available || !donor.consent} onClick={() => execute({ type: "accept", id: request.id }, "Invitation accepted. The hospital can arrange your appointment.")}>Accept invitation</Button>
              <Button variant="secondary" onClick={() => execute({ type: "decline", id: request.id }, "Invitation declined.")}>Decline</Button>
            </div>
          )} />
        </Section></div>
        <Section title="Donation appointments">
          <RequestList requests={appointments} empty="You have no upcoming appointments." actions={(request) => <p className="mt-2 text-sm">{request.appointment ?? "The hospital will choose a time."}</p>} />
        </Section>
        <div id="my-donations" className="scroll-mt-5"><Section title="Donation history"><RequestList requests={history} empty="Your verified collections will appear here." /></Section></div>
        <div id="my-impact" className="scroll-mt-5"><Section title="Your impact">
          <p className="mb-5 text-sm text-ripple-muted">See where your kindness went.</p>
          {impact.length ? <ol aria-label="Verified impact timeline" className="grid gap-4 border-l-2 border-ripple-rose pl-4">
            {impact.map((request) => <li key={request.id}>
              {request.usedAt && <time dateTime={request.usedAt} className="text-xs font-bold text-[#365743]">{displayDate.format(new Date(request.usedAt))}</time>}
              <RequestSummary request={request} />
              <ul className="mt-4 grid gap-2 text-sm font-semibold text-ripple-ink">
                <li className="flex items-center gap-2"><Check size={16} aria-hidden="true" /> Donation completed</li>
                <li className="flex items-center gap-2"><Heart size={16} aria-hidden="true" /> Blood use verified by the hospital</li>
              </ul>
              {request.gratitude && <blockquote className="mt-4 rounded-2xl bg-ripple-rose p-4 text-sm leading-6"><Quote size={20} className="mb-1 text-ripple-red" aria-hidden="true" /><p>{request.gratitude}</p><footer className="mt-1 text-ripple-muted">A grateful recipient · Fictional demo message</footer></blockquote>}
            </li>)}
          </ol> : <Empty>Impact appears when a hospital confirms use.</Empty>}
        </Section></div>
        <div id="recognition" className="scroll-mt-5"><Section title="Recognition and service records">
          <p className="text-sm leading-7">Recognition {donor?.recognition ? "requested" : "off"} · Service record {donor?.serviceRecord ? "requested" : "off"}</p>
          {donor?.recognition && impact.length > 0 && <p className="mt-2 text-sm font-semibold text-[#365743]">Thank you for giving your time to the community.</p>}
          {donor?.serviceRecord && <p className="mt-2 text-sm">Demo record · {history.length} verified {history.length === 1 ? "collection" : "collections"}.</p>}
          <Link to="/register?role=donor&edit=true" className="mt-3 inline-block text-sm font-bold text-ripple-red underline">Update preferences</Link>
        </Section></div>
      </div>}
      {data && <section className="grid overflow-hidden rounded-[2rem] bg-[#f5e5dd] sm:grid-cols-2">
        <div className="self-center p-6 sm:p-8">
          <h2 className="section-title text-ripple-ink">A stronger, healthier community through people like you.</h2>
          <Link to="/#how" reloadDocument className="mt-4 inline-flex items-center gap-2 text-sm font-bold text-ripple-red underline">See how Ripple works <ArrowRight size={16} aria-hidden="true" /></Link>
        </div>
        <img src="/images/community-donation.jpg" alt="" width={1536} height={1024} loading="lazy" decoding="async" className="h-48 w-full object-cover sm:h-full" />
      </section>}
    </>
  );
}
