import { Card } from "../../components/ui/Card";
import { ServiceStatus } from "../status/ServiceStatus";

const content = {
  donor: { title: "Donor view", description: "Invitations and donation updates will appear here." },
  patient: { title: "Patient and family view", description: "Blood requests and hospital updates will appear here." },
  hospital: { title: "Hospital view", description: "Requests awaiting hospital review will appear here." },
};

export function RolePage({ role }: { role: keyof typeof content }) {
  const { title, description } = content[role];
  return (
    <Card>
      <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">{title}</h1>
      <p className="mb-6 mt-3 leading-7">{description}</p>
      <ServiceStatus />
    </Card>
  );
}
