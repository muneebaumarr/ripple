import { Droplet } from "lucide-react";
import { Link, NavLink } from "react-router";

export function Navbar() {
  return (
    <header className="border-b border-ripple-rose">
      <nav
        aria-label="Main navigation"
        className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-8 gap-y-3 px-5 py-4 sm:px-8"
      >
        <Link to="/" className="inline-flex items-center gap-2 text-xl font-extrabold tracking-tight">
          <span className="grid size-9 place-items-center rounded-full bg-ripple-red text-white">
            <Droplet size={18} aria-hidden="true" />
          </span>
          Ripple
        </Link>
        <ul className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm font-bold sm:gap-x-7">
          <li><NavLink to="/hospital" className="hover:text-ripple-red">Hospitals</NavLink></li>
          <li><NavLink to="/login" className="hover:text-ripple-red">Log in</NavLink></li>
          <li><NavLink to="/register" className="text-ripple-red hover:underline">Join Ripple</NavLink></li>
        </ul>
      </nav>
    </header>
  );
}
