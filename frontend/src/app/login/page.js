"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useAuth } from "@/components/auth/AuthGate";
import GoogleButton from "@/components/auth/GoogleButton";
import { ErrorBanner, Icon } from "@/components/ui";
import { api } from "@/lib/api";
import { getSession, safeNext, saveSession } from "@/lib/session";

export default function Login() {
  const router = useRouter();
  const { googleClientId } = useAuth();
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);

  const done = () => router.replace(safeNext(new URLSearchParams(window.location.search).get("next")));

  // Already signed in, or sign-in isn't set up: there is nothing to do here.
  useEffect(() => {
    if (!googleClientId || getSession()) done();
  }, [googleClientId]); // eslint-disable-line react-hooks/exhaustive-deps

  async function signIn(credential) {
    setBusy(true);
    setError(null);
    try {
      saveSession(await api.signInWithGoogle(credential));
      done();
    } catch (e) {
      setError(e);
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto flex max-w-[440px] flex-col gap-4 pt-10">
      <div className="card flex flex-col items-center gap-4 py-10 text-center">
        <Icon name="account_circle" className="text-[44px] text-primary" />
        <h1 className="text-[24px] font-medium">Sign in to AI Interview Coach</h1>
        <p className="text-muted">Use your Google account so your interviews, scores and bookmarks are saved to you.</p>
        <ErrorBanner error={error} />
        {busy ? <p role="status" className="text-muted">Signing you in…</p> : googleClientId && <GoogleButton clientId={googleClientId} onCredential={signIn} onError={setError} />}
        <p className="text-xs text-muted">We receive your name, email address and Google account ID, and store only the ID with your progress.</p>
      </div>
    </div>
  );
}
