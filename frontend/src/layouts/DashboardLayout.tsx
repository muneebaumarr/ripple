import { Navigate, NavLink, Outlet, useLocation } from "react-router";
import { DemoFeedback } from "../features/demo/DemoProvider";
import { ServiceStatus } from "../features/status/ServiceStatus";
import { authClient, localDemo, useAccount } from "../features/auth/AccountSession";
import { Button } from "../components/ui/Button";
import { useState } from "react";

const views = [["/donor", "Donor"], ["/patient", "Patient or family"], ["/hospital", "Hospital preview"]] as const;

export function DashboardLayout() {
  const account = useAccount();
  const { pathname } = useLocation();
  const [signOutError, setSignOutError] = useState(false);
  const client = authClient;
  if (!localDemo) {
    if (account.loading) return <p role="status" className="site-width py-8">Loading your account</p>;
    if (account.error) return <p role="alert" className="site-width py-8">{account.error}</p>;
    if (!account.role) return <Navigate to="/login" replace />;
    if (account.role === "admin") return <p className="site-width py-8">There is no dashboard for this account.</p>;
    if (pathname !== `/${account.role}`) return <Navigate to={`/${account.role}`} replace />;
  }
  return (
    <>
      <div className="bg-ripple-rose">
        <p className="site-width py-3 text-sm font-semibold">Demonstration only · All requests, appointments and records are fictional.</p>
      </div>
      <div className="site-width grid gap-6 py-8 lg:grid-cols-[12rem_minmax(0,1fr)] lg:gap-10">
        <aside>
          <nav aria-label="Demo views" className="mb-4">
            <ul className="flex flex-wrap gap-2 lg:flex-col">
              {views.filter(([to]) => localDemo || to === pathname).map(([to, name]) => <li key={to}><NavLink to={to} className={({ isActive }) => `block rounded-xl px-4 py-3 text-sm font-bold ${isActive ? "bg-ripple-rose text-ripple-red" : "hover:bg-ripple-rose"}`}>{name}</NavLink></li>)}
            </ul>
          </nav>
          <ServiceStatus />
          {client && <Button variant="secondary" className="mt-4" onClick={async () => {
            try { setSignOutError(Boolean((await client.auth.signOut({ scope: "local" })).error)); }
            catch { setSignOutError(true); }
          }}>Sign out</Button>}
          {signOutError && <p role="alert">Sign out could not be completed. Please try again.</p>}
        </aside>
        <section className="grid min-w-0 content-start gap-4">
          <DemoFeedback />
          <Outlet />
        </section>
      </div>
    </>
  );
}
