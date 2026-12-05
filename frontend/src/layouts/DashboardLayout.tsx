import { NavLink, Outlet } from "react-router";
import { DemoFeedback } from "../features/demo/DemoProvider";
import { ServiceStatus } from "../features/status/ServiceStatus";

const views = [["/donor", "Donor"], ["/patient", "Patient or family"], ["/hospital", "Hospital preview"]] as const;

export function DashboardLayout() {
  return (
    <>
      <div className="bg-ripple-rose">
        <p className="site-width py-3 text-sm font-semibold">Demonstration only · All requests, appointments and records are fictional.</p>
      </div>
      <div className="site-width grid gap-6 py-8 lg:grid-cols-[12rem_minmax(0,1fr)] lg:gap-10">
        <aside>
          <nav aria-label="Demo views" className="mb-4">
            <ul className="flex flex-wrap gap-2 lg:flex-col">
              {views.map(([to, name]) => <li key={to}><NavLink to={to} className={({ isActive }) => `block rounded-xl px-4 py-3 text-sm font-bold ${isActive ? "bg-ripple-rose text-ripple-red" : "hover:bg-ripple-rose"}`}>{name}</NavLink></li>)}
            </ul>
          </nav>
          <ServiceStatus />
        </aside>
        <section className="grid min-w-0 content-start gap-4">
          <DemoFeedback />
          <Outlet />
        </section>
      </div>
    </>
  );
}
