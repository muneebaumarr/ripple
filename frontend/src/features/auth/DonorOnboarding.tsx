import { useState } from "react";
import type { FormEvent } from "react";
import { useNavigate } from "react-router";
import { Button } from "../../components/ui/Button";
import { Input } from "../../components/ui/Input";
import { Select } from "../../components/ui/Select";
import { useDemo } from "../demo/DemoProvider";
import { bloodGroups } from "../demo/models";
import type { DonorProfile } from "../demo/models";

export function parseDonor(form: FormData): DonorProfile | null {
  const name = String(form.get("name") ?? "").trim();
  const email = String(form.get("email") ?? "").trim();
  const location = String(form.get("location") ?? "").trim();
  const bloodGroup = bloodGroups.find((group) => group === form.get("bloodGroup"));
  const consent = form.has("consent");
  if (!name || name.length > 80 || !location || location.length > 100 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || !bloodGroup) return null;
  return { name, email, location, bloodGroup, consent, available: consent && form.has("available"), recognition: form.has("recognition"), serviceRecord: form.has("serviceRecord") };
}

const preferences = [
  ["available", "I am available to receive invitations"],
  ["consent", "I agree to receive invitations from hospitals through Ripple"],
  ["recognition", "I would like optional recognition"],
  ["serviceRecord", "I would like a community service record"],
] as const;

export function DonorOnboarding({ edit }: { edit: boolean }) {
  const { data, execute } = useDemo();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const profile = edit ? data?.donor : undefined;
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const profile = parseDonor(new FormData(event.currentTarget));
    if (!profile) { setError("Check your name, email, location and blood group."); return; }
    if (execute({ type: "profile", profile }, "Your demo preferences were saved.")) navigate("/donor");
  }
  if (edit && !data) return <p role="status">Loading preferences</p>;
  return (
    <form className="grid gap-4" onSubmit={submit}>
      <p className="text-sm leading-6">Use fictional details. Your choices stay in this demo session.</p>
      <div className="grid gap-4 sm:grid-cols-2">
        <Input label="Full name" name="name" autoComplete="name" required maxLength={80} defaultValue={profile?.name} />
        <Input label="Email" name="email" type="email" autoComplete="email" required defaultValue={profile?.email} />
        <Input label="City or area" name="location" autoComplete="address-level2" required maxLength={100} defaultValue={profile?.location} />
        <Select name="bloodGroup" label="Blood group" required defaultValue={profile?.bloodGroup ?? ""} options={[{ value: "", label: "Choose your blood group" }, ...bloodGroups.map((group) => ({ label: group, value: group }))]} />
      </div>
      <fieldset className="grid gap-3 text-sm">
        <legend className="mb-3 font-extrabold">Your preferences</legend>
        {preferences.map(([name, label]) => <label key={name} className="flex items-start gap-3"><input type="checkbox" name={name} defaultChecked={profile?.[name]} className="mt-1 size-4 accent-ripple-red" />{label}</label>)}
      </fieldset>
      {error && <p role="alert" className="text-sm text-ripple-red">{error}</p>}
      <Button type="submit" disabled={!data} className="justify-self-start">Save demo preferences</Button>
    </form>
  );
}
