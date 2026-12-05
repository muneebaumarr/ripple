import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { Bell, HandHeart } from "lucide-react";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { Input } from "../../components/ui/Input";
import { Select } from "../../components/ui/Select";
import { api } from "../../lib/api/client";
import { bloodGroups, components } from "../demo/models";
import { demoDonors } from "./demoDonors";

type Donor = typeof demoDonors[number];
type Results = {
  area: string;
  bloodGroup: string;
  fictionalDemo: boolean;
};

export function FindBloodPage() {
  const [results, setResults] = useState<Results>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [selected, setSelected] = useState<Donor>();
  const [awaitingResponse, setAwaitingResponse] = useState(false);

  useEffect(() => {
    if (!awaitingResponse) return;
    const timer = window.setTimeout(() => setAwaitingResponse(false), 1100);
    return () => window.clearTimeout(timer);
  }, [awaitingResponse]);

  async function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const area = String(form.get("area") ?? "").trim();
    const bloodGroup = String(form.get("bloodGroup"));
    setResults(undefined);
    setSelected(undefined);
    setAwaitingResponse(false);
    if (!area) { setError("Enter a city or area."); return; }
    setBusy(true);
    setError("");
    try {
      const response = await api.call<{ fictional_demo: boolean }>("/blood-availability", { method: "POST", body: {
        area, blood_group: bloodGroup.replace("−", "-"),
        component: form.get("component"),
      } });
      setResults({ area, bloodGroup, fictionalDemo: response.fictional_demo });
    } catch {
      setError("We could not check availability. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  return <div className="site-width py-10 md:py-16">
    <Card className="mx-auto max-w-2xl !bg-[#fffaf6]">
      <h1 className="section-title text-ripple-ink">Find blood near you</h1>
      <p className="mt-3 leading-7 text-ripple-muted">Enter your area and blood requirements to explore nearby volunteer donors in the demo.</p>
      <form className="mt-6 grid gap-4" onSubmit={search}>
        <Input label="City or area" name="area" required maxLength={100} autoComplete="address-level2" />
        <div className="grid gap-4 sm:grid-cols-2">
          <Select label="Blood group" name="bloodGroup" required options={[
            { value: "", label: "Choose a blood group" }, ...bloodGroups.map((group) => ({ value: group, label: group })),
          ]} />
          <Select label="Blood component" name="component" required options={[
            { value: "", label: "Choose a component" }, ...Object.entries(components).map(([value, label]) => ({ value, label })),
          ]} />
        </div>
        <Button disabled={busy} type="submit" className="justify-self-start">{busy ? "Checking availability…" : "Check availability"}</Button>
      </form>
      {error && <p role="alert" className="mt-5 text-sm font-semibold text-ripple-red">{error}</p>}
      <section className="mt-6" aria-live="polite" aria-busy={busy}>
        {results && !results.fictionalDemo && <p className="text-sm text-ripple-muted">Volunteer profiles are available in the demo. For actual blood availability, contact your treating hospital.</p>}
        {results?.fictionalDemo && <>
          <p className="mb-3 rounded-xl bg-ripple-rose px-4 py-3 text-sm font-semibold">Demo only. Volunteer names, distances, and responses are fictional.</p>
          <h2 className="text-xl font-extrabold">Nearby volunteer donors</h2>
          <p className="mt-2 text-sm leading-6 text-ripple-muted">Select a volunteer to see a sample response.</p>
          <ul className="mt-4 grid gap-2">
            {demoDonors.map((donor) => <li key={donor.name} className="flex flex-wrap items-center gap-3 rounded-xl border border-ripple-rose bg-white p-4">
              <HandHeart size={20} className="shrink-0 text-ripple-red" aria-hidden="true" />
              <div className="min-w-0 flex-1">
                <p className="font-bold">{donor.name} · {results.bloodGroup}</p>
                <p className="break-words text-sm text-ripple-muted">{results.area} · {donor.distanceKm} km away · Willing to donate</p>
              </div>
              <Button variant="secondary" disabled={awaitingResponse || selected === donor}
                aria-label={`Select ${donor.name}`}
                onClick={() => { setSelected(donor); setAwaitingResponse(true); }}>
                {selected === donor ? "Selected" : "Select volunteer"}
              </Button>
            </li>)}
          </ul>
        </>}
      </section>
      <div role="status" aria-live="polite">
        {selected && <div className="mt-5 flex gap-3 rounded-xl bg-ripple-rose p-4">
          <Bell size={20} className="shrink-0 text-ripple-red" aria-hidden="true" />
          <div>
            <p className="font-bold">{awaitingResponse ? "Waiting for a demo donor response" : selected.response === "accepted" ? "Demo donor accepted" : "Demo donor declined"}</p>
            <p className="mt-1 text-sm leading-6 text-ripple-muted">{awaitingResponse ? selected.name : selected.response === "accepted"
              ? `${selected.name} agreed to help in this demo. A hospital would still need to confirm eligibility and arrange the donation.`
              : `${selected.name} is unavailable in this demo. You can select another volunteer.`}</p>
          </div>
        </div>}
      </div>
    </Card>
  </div>;
}
