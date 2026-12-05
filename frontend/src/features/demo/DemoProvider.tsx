import { createContext, useContext, useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { useLocation } from "react-router";
import { executeDemo, loadDemo } from "./service";
import type { DemoAction, DemoActor, DemoSnapshot, DonorActor } from "./models";
import { Button } from "../../components/ui/Button";
import { ApiError } from "../../lib/api/client";

type DemoContextValue = {
  data: DemoSnapshot | null;
  execute: (action: DemoAction, message: string) => Promise<boolean>;
  busy: boolean;
  notice: string;
  failure: string;
  retry: () => void;
  donorActor: DonorActor;
  selectDonor: (id: DonorActor) => void;
};

const DemoContext = createContext<DemoContextValue | null>(null);
type Snapshot = { actor: DemoActor; attempt: number; data?: DemoSnapshot; error?: string };

export function DemoProvider({ children }: { children: ReactNode }) {
  const location = useLocation();
  const [donorActor, selectDonor] = useState<DonorActor>("amina");
  const onboarding = location.pathname === "/register" && new URLSearchParams(location.search).get("role") === "donor";
  const actor: DemoActor | null = location.pathname === "/hospital" ? "hospital"
    : location.pathname === "/patient" ? "patient"
    : location.pathname === "/donor" || onboarding ? donorActor : null;
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [notice, setNotice] = useState("");
  const [failure, setFailure] = useState("");
  const [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const inFlight = useRef(false);
  const retryKey = useRef<{ operation: string; key: string } | null>(null);
  const data = snapshot?.actor === actor ? snapshot.data ?? null : null;
  const loadError = snapshot?.actor === actor && snapshot.attempt === attempt ? snapshot.error ?? "" : "";
  const refreshing = actor !== null && (snapshot?.actor !== actor || snapshot.attempt !== attempt);

  useEffect(() => {
    if (!actor) return;
    const controller = new AbortController();
    let timer: number | undefined;
    async function refresh(currentActor: DemoActor, background = false) {
      try {
        const result = await loadDemo(currentActor, controller.signal);
        if (!controller.signal.aborted && !(background && inFlight.current)) setSnapshot({ actor: currentActor, attempt, data: result });
      } catch (error: unknown) {
        if (!controller.signal.aborted) {
          if (!background) setSnapshot({ actor: currentActor, attempt, error: messageFor(error, "The demo could not load. Please try again.") });
        }
      } finally {
        if (!controller.signal.aborted && (currentActor === "amina" || currentActor === "bilal")) {
          timer = window.setTimeout(() => void refresh(currentActor, true), 5000);
        }
      }
    }
    void refresh(actor);
    return () => { controller.abort(); window.clearTimeout(timer); };
  }, [actor, attempt]);

  async function execute(action: DemoAction, message: string) {
    if (!actor || inFlight.current || refreshing) return false;
    inFlight.current = true;
    setBusy(true);
    setFailure("");
    setNotice("");
    const operation = JSON.stringify([actor, action]);
    const key = retryKey.current?.operation === operation ? retryKey.current.key : crypto.randomUUID();
    try {
      await executeDemo(actor, action, key);
      retryKey.current = null;
      setNotice(message);
      setAttempt((value) => value + 1);
      return true;
    } catch (error) {
      retryKey.current = error instanceof ApiError && error.status < 500 ? null : { operation, key };
      setFailure(messageFor(error, "The service could not respond. Please try again."));
      if (error instanceof ApiError && error.status === 409) setAttempt((value) => value + 1);
      return false;
    } finally {
      inFlight.current = false;
      setBusy(false);
    }
  }

  function retry() {
    setFailure("");
    setAttempt((value) => value + 1);
  }

  return <DemoContext.Provider value={{
    data, execute, notice, failure: failure || loadError, retry, donorActor, selectDonor, busy: busy || refreshing,
  }}>{children}</DemoContext.Provider>;
}

function messageFor(error: unknown, fallback: string) {
  return error instanceof ApiError || (error instanceof Error && !(error instanceof TypeError)) ? error.message : fallback;
}

export function useDemo() {
  const context = useContext(DemoContext);
  if (!context) throw new Error("Demo provider required");
  return context;
}

export function DemoFeedback() {
  const { data, notice, failure, retry, busy } = useDemo();
  return (
    <>
      <div role="status" className="text-sm font-semibold text-[#365743]">{notice || (!data && !failure ? "Loading demo records" : busy ? "Updating demo records" : "")}</div>
      {failure && <div role="alert" className="text-sm font-semibold text-ripple-red">{failure}{!data && <Button onClick={retry} variant="secondary" className="ml-3">Try again</Button>}</div>}
    </>
  );
}
