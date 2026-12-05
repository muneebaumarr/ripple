import { Route, Routes } from "react-router";
import { ButtonLink } from "../components/ui/Button";
import { AccountPreview } from "../features/auth/AccountPreview";
import { RolePage } from "../features/dashboard/RolePage";
import { LandingPage } from "../features/landing/LandingPage";
import { DashboardLayout } from "../layouts/DashboardLayout";
import { PublicLayout } from "../layouts/PublicLayout";

export function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route index element={<LandingPage />} />
        <Route path="login" element={<AccountPreview mode="login" />} />
        <Route path="register" element={<AccountPreview mode="register" />} />
        <Route element={<DashboardLayout />}>
          <Route path="donor" element={<RolePage role="donor" />} />
          <Route path="patient" element={<RolePage role="patient" />} />
          <Route path="hospital" element={<RolePage role="hospital" />} />
        </Route>
        <Route
          path="*"
          element={
            <div className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
              <h1 className="text-3xl font-extrabold">Page unavailable</h1>
              <ButtonLink to="/" className="mt-6">Return home</ButtonLink>
            </div>
          }
        />
      </Route>
    </Routes>
  );
}
