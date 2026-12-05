import { Link } from "react-router";
import { Brand } from "./Navbar";

export function Footer() {
  return (
    <footer className="border-t border-[#eaded8]">
      <div className="site-width flex flex-wrap items-center justify-between gap-5 py-7">
        <Brand />
        <nav aria-label="Footer navigation" className="flex flex-wrap gap-x-6 gap-y-2 text-sm font-semibold">
          <Link to="/#faq" reloadDocument className="hover:underline">Questions</Link>
          <Link to="/donor" className="hover:underline">Explore demo</Link>
          <Link to="/hospital" className="hover:underline">Hospital demo</Link>
        </nav>
      </div>
    </footer>
  );
}
