import { Route, Routes } from "react-router";
import { ButtonLink } from "../components/ui/Button";
import { AccountPreview } from "../features/auth/AccountPreview";
import { AccountSession, useAccount } from "../features/auth/AccountSession";
import { DonorPage } from "../features/dashboard/DonorPage";
import { HospitalPage } from "../features/dashboard/HospitalPage";
import { PatientPage } from "../features/dashboard/PatientPage";
import { DemoProvider } from "../features/demo/DemoProvider";
import { LandingPage } from "../features/landing/LandingPage";
import { FindBloodPage } from "../features/availability/FindBloodPage";
import { DashboardLayout } from "../layouts/DashboardLayout";
import { PublicLayout } from "../layouts/PublicLayout";

export function App() {
  return <AccountSession><AccountRoutes /></AccountSession>;
}

function AccountRoutes() {
  const { userId } = useAccount();
  return (
    <DemoProvider key={userId}>
      <Routes>
        <Route element={<PublicLayout />}>
          <Route index element={<LandingPage />} />
          <Route path="find-blood" element={<FindBloodPage />} />
          <Route path="login" element={<AccountPreview mode="login" />} />
          <Route path="register" element={<AccountPreview mode="register" />} />
          <Route element={<DashboardLayout />}>
            <Route path="donor" element={<DonorPage />} />
            <Route path="patient" element={<PatientPage />} />
            <Route path="hospital" element={<HospitalPage />} />
          </Route>
          <Route path="*" element={<div className="site-width py-14"><h1 className="section-title">Page unavailable</h1><ButtonLink to="/" className="mt-6">Return home</ButtonLink></div>} />
        </Route>
      </Routes>
    </DemoProvider>
  );
}
