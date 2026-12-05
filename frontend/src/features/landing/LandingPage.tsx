import { ArrowUpRight, Droplet, HeartHandshake, Hospital } from "lucide-react";
import { ButtonLink } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

export function LandingPage() {
  return (
    <div className="mx-auto max-w-6xl px-5 pb-14 pt-9 sm:px-8 sm:pt-14">
      <section className="grid overflow-hidden rounded-[2rem] bg-ripple-rose lg:grid-cols-[1.35fr_1fr]">
        <div className="px-6 py-12 sm:px-12 sm:py-16 lg:py-20">
          <h1 className="max-w-2xl text-4xl font-extrabold leading-[1.08] tracking-[-0.055em] sm:text-6xl">
            Every donation.<br /> A connection.<br />
            <span className="text-ripple-red">A difference.</span>
          </h1>
          <p className="mt-6 max-w-md text-base leading-7 sm:text-lg">
            Ripple brings donors, families and hospitals together around blood donation.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <ButtonLink to="/donor">Become a donor <ArrowUpRight size={17} aria-hidden="true" /></ButtonLink>
            <ButtonLink to="/patient" variant="secondary">I need blood</ButtonLink>
          </div>
        </div>
        <div className="relative hidden min-h-64 items-center justify-center overflow-hidden bg-[#edd3ce] lg:flex" aria-hidden="true">
          <div className="absolute size-[29rem] rounded-full border border-ripple-red/15" />
          <div className="absolute size-[23rem] rounded-full border border-ripple-red/20" />
          <div className="absolute size-[17rem] rounded-full border border-ripple-red/25" />
          <div className="grid size-44 place-items-center rounded-full bg-ripple-red text-white shadow-xl">
            <Droplet size={77} strokeWidth={1.25} />
          </div>
        </div>
      </section>
      <div className="mt-6 grid gap-4 sm:grid-cols-2">
        <Card>
          <HeartHandshake className="text-ripple-red" aria-hidden="true" />
          <h2 className="mt-3 text-lg font-extrabold">Give when you can</h2>
          <p className="mt-2 text-sm leading-6">Choose when to respond to an invitation from a hospital.</p>
        </Card>
        <Card>
          <Hospital className="text-ripple-red" aria-hidden="true" />
          <h2 className="mt-3 text-lg font-extrabold">Know where your request stands</h2>
          <p className="mt-2 text-sm leading-6">Follow updates as the hospital reviews and handles a request.</p>
        </Card>
      </div>
    </div>
  );
}
