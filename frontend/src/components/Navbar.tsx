import { Droplet, Heart } from "lucide-react";
import { Link } from "react-router";
import { ButtonLink } from "./ui/Button";

export function Brand() {
  return (
    <Link to="/" className="inline-flex items-center gap-2 text-xl font-extrabold tracking-tight text-ripple-red">
      <span className="relative grid size-9 place-items-center" aria-hidden="true">
        <Droplet size={36} className="fill-ripple-red drop-shadow-[0_2px_2px_#a52b3540]" />
        <Heart size={12} className="absolute top-[15px] fill-white text-white" />
      </span>
      Ripple
    </Link>
  );
}

export function Navbar() {
  return (
    <header className="border-b border-[#eaded8]">
      <nav aria-label="Main navigation" className="site-width flex min-h-19 flex-wrap items-center justify-between gap-x-5 gap-y-2 py-3">
        <Brand />
        <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm font-bold sm:gap-x-8">
          <Link to="/#how" reloadDocument className="hidden hover:text-ripple-red sm:inline">How it works</Link>
          <Link to="/login" className="hover:text-ripple-red">Log in</Link>
          <ButtonLink to="/register" variant="secondary" className="!min-h-10 !px-4 !py-2">Join Ripple</ButtonLink>
        </div>
      </nav>
    </header>
  );
}
