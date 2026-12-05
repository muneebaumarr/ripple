import { useEffect, useState } from "react";
import { Badge } from "../../components/ui/Badge";
import { api } from "../../lib/api/client";

type Status = "checking" | "connected" | "unavailable";

const presentation = {
  checking: { text: "Checking service connection", tone: "neutral" },
  connected: { text: "Service connected", tone: "positive" },
  unavailable: { text: "Service unavailable", tone: "attention" },
} as const;

export function ServiceStatus() {
  const [status, setStatus] = useState<Status>("checking");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    void api.getHealth(controller.signal).then(
      () => { if (!controller.signal.aborted) setStatus("connected"); },
      () => { if (!controller.signal.aborted) setStatus("unavailable"); },
    );
    return () => controller.abort();
  }, [attempt]);

  const { text, tone } = presentation[status];
  return (
    <div className="flex flex-wrap items-center gap-3">
      <span role="status"><Badge tone={tone}>{text}</Badge></span>
      {status === "unavailable" && (
        <button
          type="button"
          className="text-sm font-bold text-ripple-red underline"
          onClick={() => {
            setStatus("checking");
            setAttempt((previous) => previous + 1);
          }}
        >
          Try again
        </button>
      )}
    </div>
  );
}
