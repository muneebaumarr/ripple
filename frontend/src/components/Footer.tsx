import { Link } from "react-router";

export function Footer() {
  return (
    <footer className="border-t border-ripple-rose">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-5 py-6 text-sm sm:px-8">
        <Link to="/" className="font-extrabold text-ripple-red">Ripple</Link>
        <Link to="/hospital" className="hover:underline">Hospital view</Link>
      </div>
    </footer>
  );
}
