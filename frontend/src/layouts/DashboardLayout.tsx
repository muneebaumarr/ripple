import { NavLink, Outlet } from "react-router";

const views = [
  { to: "/donor", name: "Donor" },
  { to: "/patient", name: "Patient or family" },
  { to: "/hospital", name: "Hospital" },
];

export function DashboardLayout() {
  return (
    <div className="mx-auto grid max-w-6xl gap-8 px-5 py-10 sm:px-8 lg:grid-cols-[13rem_minmax(0,1fr)]">
      <nav aria-label="Demo views">
        <ul className="flex flex-wrap gap-2 lg:flex-col">
          {views.map(({ to, name }) => (
            <li key={to}>
              <NavLink
                to={to}
                className={({ isActive }) =>
                  `block rounded-xl px-4 py-3 text-sm font-bold ${isActive
                    ? "bg-ripple-rose text-ripple-red"
                    : "hover:bg-ripple-rose"}`
                }
              >
                {name}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <section className="min-w-0">
        <Outlet />
      </section>
    </div>
  );
}
