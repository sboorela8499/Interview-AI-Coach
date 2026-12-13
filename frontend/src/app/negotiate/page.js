"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import SetupForm from "@/components/negotiation/SetupForm";
import { ErrorBanner, PageHeader } from "@/components/ui";
import { api } from "@/lib/api";

export default function Negotiate() {
  const router = useRouter();
  const [error, setError] = useState(null);
  const [starting, setStarting] = useState(false);

  async function start(setup) {
    setStarting(true);
    setError(null);
    try {
      const { id } = await api.startNegotiation(setup);
      router.push(`/negotiate/${id}`);
    } catch (e) {
      setError(e);
      setStarting(false);
    }
  }

  return (
    <div className="mx-auto max-w-[720px]">
      <PageHeader title="Negotiation coach" subtitle="Practise asking for more, out loud, with an AI" />
      <div className="flex flex-col gap-3" aria-busy={starting}>
        <ErrorBanner error={error} />
        <SetupForm onStart={start} />
      </div>
    </div>
  );
}
