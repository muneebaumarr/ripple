import { useState } from "react";
import { ArrowLeft, ArrowRight, Check, HandHeart } from "lucide-react";
import { Link, useSearchParams } from "react-router";
import { Button, ButtonLink } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";
import { Input } from "../../components/ui/Input";
import { DonorOnboarding } from "./DonorOnboarding";

export function AccountPreview({ mode }: { mode: "login" | "register" }) {
  const [params] = useSearchParams();
  const [notice, setNotice] = useState(false);
  const role = params.get("role");
  const edit = role === "donor" && params.get("edit") === "true";
  const choosing = mode === "register" && role !== "donor" && role !== "patient";
  const [selection, setSelection] = useState<"donor" | "patient">("donor");
  return (
    <div className="site-width py-12 md:py-16">
      <Card className="mx-auto max-w-2xl !border-[#ecd7d1] !bg-[#fffaf6]">
        {mode === "register" && !edit && <nav aria-label="Registration progress" className="mb-6 flex items-center justify-between gap-3 text-sm font-bold text-ripple-muted">
          <Link to={choosing ? "/" : "/register"} className="inline-flex items-center gap-2 text-ripple-red"><ArrowLeft size={17} aria-hidden="true" /> Back</Link>
          <span>{choosing ? "Step 1 of 2 · Choose a role" : "Step 2 of 2 · Your details"}</span>
        </nav>}
        <h1 className="section-title text-ripple-ink">{mode === "login" ? "Log in" : edit ? "Donor preferences" : "Join your community of lifesavers"}</h1>
        {mode === "register" && !edit && <p className="mt-3 text-ripple-muted">One small act can mean everything</p>}
        {choosing && (
          <>
            <figure className="my-6">
              <img src="/images/ripple-volunteers.jpg" alt="Three volunteers sharing a smile at a community center" width={1536} height={1024} decoding="async" className="aspect-[2/1] h-auto w-full rounded-3xl object-cover" />
              <figcaption className="mt-2 text-right text-xs text-ripple-muted">Illustration with fictional people</figcaption>
            </figure>
            <fieldset className="grid gap-2">
              <legend className="mb-2 text-sm font-bold">Choose a role</legend>
              {([["donor", "I want to help"], ["patient", "I need blood"]] as const).map(([value, label]) => (
                <label key={value} className="flex cursor-pointer items-center gap-3 rounded-2xl border border-ripple-rose bg-ripple-rose/65 px-4 py-3 font-bold text-ripple-ink focus-within:outline-2 focus-within:outline-ripple-red">
                  <input className="size-4 accent-ripple-red" type="radio" name="previewRole" value={value} checked={selection === value} onChange={() => setSelection(value)} />
                  <span className="ripple-icon" aria-hidden="true">{selection === value ? <Check size={21} /> : <HandHeart size={21} />}</span>{label}
                </label>
              ))}
            </fieldset>
            <ButtonLink to={`/register?role=${selection}`} className="mt-5 w-full">Continue <ArrowRight size={18} aria-hidden="true" /></ButtonLink>
          </>
        )}
        {mode === "register" && !choosing && !edit && (
          <nav aria-label="Choose a role" className="my-5 flex flex-wrap gap-2">
            <ButtonLink to="/register?role=donor" variant={role === "donor" ? "primary" : "secondary"} aria-current={role === "donor" ? "page" : undefined}>I want to donate</ButtonLink>
            <ButtonLink to="/register?role=patient" variant={role === "patient" ? "primary" : "secondary"} aria-current={role === "patient" ? "page" : undefined}>I need blood</ButtonLink>
          </nav>
        )}
        {mode === "register" && role === "donor" ? <DonorOnboarding key={String(edit)} edit={edit} /> : !choosing && (
          <>
            <p className="my-4 leading-7">Accounts will be available after sign in is connected. Use example details to preview this form.</p>
            {(mode === "login" || role === "patient") && (
              <form className="grid gap-4" onSubmit={(event) => { event.preventDefault(); setNotice(true); }}>
                {mode === "register" && <Input label="Full name" autoComplete="name" name="name" required maxLength={80} />}
                <Input label="Email" autoComplete="email" name="email" type="email" required />
                <Input label="Password" autoComplete={mode === "login" ? "current-password" : "new-password"} name="password" type="password" required />
                <Button type="submit" className="justify-self-start">{mode === "login" ? "Preview sign in" : "Preview registration"}</Button>
              </form>
            )}
            {notice && <p role="status" className="mt-3 text-sm font-semibold">Form checked. This demo did not create an account or send your details.</p>}
            <Link className="mt-5 inline-block text-sm font-bold text-ripple-red underline" to={role === "patient" ? "/patient" : "/donor"}>Explore the demo</Link>
          </>
        )}
      </Card>
    </div>
  );
}
