import { createContext, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { createClient } from "@supabase/supabase-js";
import type { Session } from "@supabase/supabase-js";
import { api } from "../../lib/api/client";

type Role = "donor" | "patient" | "hospital" | "admin";
const url = import.meta.env.VITE_SUPABASE_URL;
const key = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY;
export const authClient = typeof url === "string" && url.startsWith("https://")
  && typeof key === "string" && key.startsWith("sb_publishable_") ? createClient(url, key) : null;
export const localDemo = !authClient && import.meta.env.VITE_RIPPLE_DEMO === "true";

type Account = { token?: string; role?: Role; userId?: string; loading: boolean; error?: string };
const AccountContext = createContext<Account>({ loading: false });
export const useAccount = () => useContext(AccountContext);

export function AccountSession({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null | undefined>(authClient ? undefined : null);
  const [resolved, setResolved] = useState<Account>();
  const token = session?.access_token;
  const userId = session?.user.id;

  useEffect(() => {
    const listener = authClient?.auth.onAuthStateChange((_event, value) => setSession(value));
    return () => listener?.data.subscription.unsubscribe();
  }, []);

  useEffect(() => {
    if (!token) return;
    const controller = new AbortController();
    void api.call<{ role: Role }>("/me", { token, signal: controller.signal }).then(
      ({ role }) => { if (!controller.signal.aborted) setResolved({ token, userId, role, loading: false }); },
      () => { if (!controller.signal.aborted) setResolved({ token, userId, error: "Your account could not be loaded. Try signing in again.", loading: false }); },
    );
    return () => controller.abort();
  }, [token, userId]);

  const account = userId && resolved?.userId === userId && (resolved.role || resolved.token === token)
    ? { ...resolved, token } : { userId, loading: session === undefined || Boolean(token) };
  return <AccountContext.Provider value={account}>{children}</AccountContext.Provider>;
}
