import { ArrowRight, CalendarHeart, ClipboardCheck, Droplet, HandHeart, Heart, ShieldCheck } from "lucide-react";
import { ButtonLink } from "../../components/ui/Button";

const steps = [
  { title: "Ask for help", detail: "A patient or family shares a blood request with a hospital.", icon: HandHeart },
  { title: "The hospital checks", detail: "Staff verify the request and check whether suitable blood is already available.", icon: ClipboardCheck },
  { title: "Give when you can", detail: "If more blood is needed, the hospital can invite donors and arrange a visit.", icon: CalendarHeart },
  { title: "See where it went", detail: "The hospital confirms when the donation is collected and when it is used.", icon: Heart },
];

const answers = [
  ["Who decides if I can donate?", "Qualified hospital staff check your eligibility and whether a donation is suitable."],
  ["Do I have to accept an invitation?", "No. You can decline an invitation or pause your availability at any time."],
  ["When will I see the impact of a donation?", "You can see a verified impact update after hospital staff confirm that a donation was used."],
  ["Can I use this website to request blood today?", "This is a demonstration with fictional records. If you need blood now, contact your treating hospital."],
];

export function LandingPage() {
  return (
    <>
      <section className="site-width grid items-center gap-x-12 gap-y-6 py-10 md:grid-cols-2 md:grid-rows-[1fr_1fr] md:py-16 lg:py-20">
        <div className="md:self-end">
          <h1 className="text-[clamp(2.65rem,6.3vw,5.3rem)] font-extrabold leading-[1.03] tracking-[-0.055em]">
            Every donation.<br /> A connection.<br /> <span className="text-ripple-red">A difference.</span>
          </h1>
          <p className="mt-6 max-w-md text-base leading-8 text-[#514643] sm:text-lg">
            Join a community of kind people who give blood and see the real impact of their help.
          </p>
        </div>
        <div className="md:col-start-1 md:row-start-2 md:self-start">
          <div className="grid gap-3 sm:flex sm:flex-wrap">
            <ButtonLink to="/register?role=donor">Join as a donor <ArrowRight size={16} aria-hidden="true" /></ButtonLink>
            <ButtonLink to="/register?role=patient" variant="secondary">I need blood</ButtonLink>
          </div>
          <p className="mt-5 text-sm text-ripple-muted">Already have an account? <a href="/login" className="font-bold text-ripple-red underline">Sign in</a></p>
        </div>
        <figure className="row-start-2 md:col-start-2 md:row-span-2 md:row-start-1">
          <div className="ripple-photo">
            <img src="/images/donor-in-chair.jpg" alt="A smiling donor sitting in a chair at a community donation center" width={1122} height={1402} fetchPriority="high" className="aspect-[4/3] h-auto w-full bg-ripple-rose object-cover object-[50%_40%] md:aspect-[1/1]" />
          </div>
          <figcaption className="mt-2 text-right text-xs text-[#645653]">Illustration with fictional people</figcaption>
        </figure>
      </section>

      <section id="how" className="scroll-mt-6 border-y border-[#eaded8] bg-white">
        <div className="site-width py-14 md:py-20">
          <h2 className="section-title">How Ripple works</h2>
          <p className="mt-3 max-w-xl text-[#514643]">Follow a donation from a request for help to verified use.</p>
          <ol className="mt-9 grid gap-x-8 gap-y-8 sm:grid-cols-2 lg:grid-cols-4">
            {steps.map(({ title, detail, icon: Icon }) => (
              <li key={title} className="border-t border-[#eaded8] pt-5">
                <span className="ripple-icon"><Icon size={22} aria-hidden="true" /></span>
                <h3 className="mt-4 text-lg font-extrabold">{title}</h3>
                <p className="mt-2 text-sm leading-7 text-[#514643]">{detail}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <section className="site-width grid gap-5 py-14 md:grid-cols-2 md:py-20">
        <article className="rounded-[2rem] bg-ripple-rose p-7 sm:p-10">
          <span className="ripple-icon"><ShieldCheck size={23} aria-hidden="true" /></span>
          <h2 className="section-title mt-5">See where your kindness went.</h2>
          <p className="mt-4 leading-7">Collection and use are confirmed separately by the hospital. When use is confirmed, you can see it in your impact history. A recipient can also choose to send an anonymous thank you.</p>
        </article>
        <article className="rounded-[2rem] bg-[#e8efe8] p-7 sm:p-10">
          <span className="ripple-icon"><Droplet size={23} aria-hidden="true" /></span>
          <h2 className="section-title mt-5">Give hope when you are ready.</h2>
          <p className="mt-4 leading-7">Tell us when you are open to invitations. If you want to mark your contribution, you can choose recognition or a personal community service record.</p>
        </article>
      </section>

      <section id="faq" className="site-width scroll-mt-6 pb-16 md:grid md:grid-cols-[1fr_1.6fr] md:gap-10">
        <h2 className="section-title mb-5">Frequently asked questions</h2>
        <div className="border-t border-[#eaded8]">
          {answers.map(([question, answer]) => (
            <details key={question} className="border-b border-[#eaded8] py-4">
              <summary className="cursor-pointer font-bold">{question}</summary>
              <p className="mt-3 text-sm leading-7 text-[#514643]">{answer}</p>
            </details>
          ))}
        </div>
      </section>

      <section className="bg-ripple-red text-white">
        <div className="site-width flex flex-wrap items-center justify-between gap-6 py-11">
          <div><h2 className="section-title">Make room for kindness.</h2><p className="mt-2 text-white/90">Explore Ripple with fictional records.</p></div>
          <ButtonLink to="/register" variant="secondary" className="!border-white !bg-white hover:!bg-ripple-rose">Join Ripple <ArrowRight size={16} aria-hidden="true" /></ButtonLink>
        </div>
      </section>
    </>
  );
}
