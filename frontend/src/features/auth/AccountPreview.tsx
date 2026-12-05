import { ButtonLink } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

type AccountPreviewProps = { mode: "login" | "register" };

export function AccountPreview({ mode }: AccountPreviewProps) {
  return (
    <div className="mx-auto max-w-xl px-5 py-14 sm:px-8">
      <Card>
        <h1 className="text-3xl font-extrabold tracking-tight">
          {mode === "login" ? "Log in" : "Join Ripple"}
        </h1>
        <p className="mt-4 leading-7">Accounts will be available in a later release. You can explore the demo now.</p>
        <ButtonLink to="/donor" className="mt-6">Explore the demo</ButtonLink>
      </Card>
    </div>
  );
}
