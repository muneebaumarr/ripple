import { useState } from "react";
import type { FormEvent } from "react";
import { useNavigate } from "react-router";
import { Button } from "../../components/ui/Button";
import { Input } from "../../components/ui/Input";
import { Select } from "../../components/ui/Select";
import { DemoFeedback, useDemo } from "../demo/DemoProvider";
import { bloodGroups } from "../demo/models";
import type { DonorProfile } from "../demo/models";
import { localDemo } from "./AccountSession";

export function parseDonor(form: FormData): DonorProfile | null {
  const name = String(form.get("name") ?? "").trim();
  const email = String(form.get("email") ?? "").trim();
  const location = String(form.get("location") ?? "").trim();
  const bloodGroup = bloodGroups.find((group) => group === form.get("bloodGroup"));
  const consent = form.has("consent");
  if (!name || name.length > 80 || !location || location.length > 100 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email) || !bloodGroup) return null;
  return { name, email, location, bloodGroup, consent, available: consent && form.has("available"),
    readyForScreening: form.has("readyForScreening"), recognition: form.has("recognition"), serviceRecord: form.has("serviceRecord") };
}

const preferences = [
  ["available", "I am available to receive invitations"],
  ["consent", "I agree to receive invitations from hospitals through Ripple"],
  ["readyForScreening", "I am willing to complete the hospital screening"],
  ["recognition", "I would like optional recognition"],
  ["serviceRecord", "I would like a community service record"],
] as const;

export function DonorFields({ profile }: { profile?: DonorProfile }) {
  return (
    <>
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
    </>
  );
}

export function DonorOnboarding({ edit, initialProfile }: { edit: boolean; initialProfile?: DonorProfile }) {
  const { data, execute, busy, failure } = useDemo();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const profile = edit && data?.role === "donor" ? data.donor : initialProfile;
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const profile = parseDonor(new FormData(event.currentTarget));
    if (!profile) { setError("Check your name, email, location and blood group."); return; }
    setError("");
    if (await execute({ type: "profile", profile }, "Your preferences were saved.")) navigate("/donor");
  }
  if (edit && !profile) return <DemoFeedback />;
  return (
    <form className="grid gap-4" onSubmit={submit}>
      <p className="text-sm leading-6">{localDemo ? "Use fictional details. Your choices are saved in this local demo." : "Choose when and how you would like to help."}</p>
      <DonorFields profile={profile} />
      {error && <p role="alert" className="text-sm text-ripple-red">{error}</p>}
      {failure && <p role="alert" className="text-sm text-ripple-red">{failure}</p>}
      <Button type="submit" disabled={(localDemo && !data) || busy} className="justify-self-start">{localDemo ? "Save demo preferences" : "Save preferences"}</Button>
    </form>
  );
}
