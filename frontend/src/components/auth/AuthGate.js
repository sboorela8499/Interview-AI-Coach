"use client";

import { usePathname, useRouter } from "next/navigation";
import { createContext, useContext, useEffect, useState } from "react";
import { ErrorBanner, Skeleton } from "@/components/ui";
import { api } from "@/lib/api";
import { clearSession, getSession } from "@/lib/session";

const AuthContext = createContext({ user: null, googleClientId: "", signOut: () => {} });
export const useAuth = () => useContext(AuthContext);

/** Shows the app only to signed-in users, when the server has sign-in turned on. */
export default function AuthGate({ children }) {
  const path = usePathname();
  const router = useRouter();
  const [config, setConfig] = useState(null);
  const [error, setError] = useState(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    setError(null);
    api.authConfig().then(setConfig).catch((e) => {
      if (e.status === 404) setConfig({ enabled: false }); // an API without sign-in
      else setError(e);
    });
  }, [attempt]);

  const session = config ? getSession() : null;
  const mustSignIn = config?.enabled && !session && path !== "/login";

  useEffect(() => {
    if (mustSignIn) router.replace(`/login?next=${encodeURIComponent(path + window.location.search)}`);
  }, [mustSignIn, path, router]);

  if (error) {
    return <div className="mx-auto max-w-[520px] px-4 pt-16"><ErrorBanner error={error} onRetry={() => setAttempt((n) => n + 1)} /></div>;
  }
  if (!config || mustSignIn) {
    return <div className="mx-auto max-w-[520px] px-4 pt-16"><p className="mb-4 text-center text-muted">Starting up… this can take a minute after a quiet spell.</p><Skeleton /></div>;
  }

  const signOut = () => {
    window.google?.accounts.id.disableAutoSelect();
    clearSession();
    window.location.assign("/login"); // a full load drops anything held in memory
  };

  return (
    <AuthContext.Provider value={{ user: config.enabled ? session?.user ?? null : null, googleClientId: config.enabled ? config.google_client_id : "", signOut }}>
      {children}
    </AuthContext.Provider>
  );
}
