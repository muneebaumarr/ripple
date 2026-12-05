import { createContext, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { createDemoService } from "./service";
import type { DemoAction, DemoSnapshot } from "./models";
import { Button } from "../../components/ui/Button";

type DemoContextValue = { data: DemoSnapshot | null; execute: (action: DemoAction, message: string) => boolean; notice: string; failure: string; retry: () => void };
const DemoContext = createContext<DemoContextValue | null>(null);

export function DemoProvider({ children }: { children: ReactNode }) {
  const [service] = useState(createDemoService);
  const [data, setData] = useState<DemoSnapshot | null>(null);
  const [notice, setNotice] = useState("");
  const [failure, setFailure] = useState("");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let active = true;
    void service.load().then(
      (result) => { if (active) setData(result); },
      () => { if (active) setFailure("The demo could not load. Please try again."); },
    );
    return () => { active = false; };
  }, [attempt, service]);

  function execute(action: DemoAction, message: string) {
    setFailure("");
    setNotice("");
    try {
      setData(service.execute(action));
      setNotice(message);
      return true;
    } catch (error) {
      setFailure(error instanceof Error ? error.message : "Please try again.");
      return false;
    }
  }

  function retry() {
    setFailure("");
    setAttempt((value) => value + 1);
  }

  return <DemoContext.Provider value={{ data, execute, notice, failure, retry }}>{children}</DemoContext.Provider>;
}

export function useDemo() {
  const context = useContext(DemoContext);
  if (!context) throw new Error("Demo provider required");
  return context;
}

export function DemoFeedback() {
  const { data, notice, failure, retry } = useDemo();
  return (
    <>
      <div role="status" className="text-sm font-semibold text-[#365743]">{notice || (!data && !failure ? "Loading demo records" : "")}</div>
      {failure && <div role="alert" className="text-sm font-semibold text-ripple-red">{failure}{!data && <Button onClick={retry} variant="secondary" className="ml-3">Try again</Button>}</div>}
    </>
  );
}
