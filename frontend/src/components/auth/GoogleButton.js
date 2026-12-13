"use client";

import { useEffect, useRef, useState } from "react";

const SCRIPT = "https://accounts.google.com/gsi/client";

/** Google's own sign-in button. `onCredential` receives the signed ID token. */
export default function GoogleButton({ clientId, onCredential, onError }) {
  const holder = useRef(null);
  const handler = useRef(onCredential);
  handler.current = onCredential;
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (window.google?.accounts) return setReady(true);
    const script = document.createElement("script");
    script.src = SCRIPT;
    script.async = true;
    script.onload = () => setReady(true);
    script.onerror = () => {
      script.remove();
      onError({ message: "Couldn't load Google sign-in. Check your connection or ad blocker, then reload." });
    };
    document.head.appendChild(script);
  }, [onError]);

  useEffect(() => {
    if (!ready) return;
    window.google.accounts.id.initialize({ client_id: clientId, callback: (r) => handler.current(r.credential) });
    window.google.accounts.id.renderButton(holder.current, { theme: "filled_black", size: "large", shape: "pill", text: "signin_with", width: 280 });
  }, [ready, clientId]);

  return <div ref={holder} className="flex min-h-11 justify-center" />;
}
