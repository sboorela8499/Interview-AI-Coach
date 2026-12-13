"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import Conversation from "@/components/negotiation/Conversation";
import Feedback from "@/components/negotiation/Feedback";
import ReplyBox from "@/components/negotiation/ReplyBox";
import { speak, stopSpeaking } from "@/components/negotiation/speech";
import { AiLoader, ErrorBanner, PageHeader, Skeleton } from "@/components/ui";
import { api, useLoad } from "@/lib/api";

export default function Negotiation() {
  const { id } = useParams();
  const loader = useCallback(() => api.negotiation(id), [id]);
  const { data, error, loading, reload, setData } = useLoad(loader);
  const [pending, setPending] = useState(null);
  const [reviewing, setReviewing] = useState(false);
  const [actionError, setActionError] = useState(null);
  const [aloud, setAloud] = useState(true);
  const spoken = useRef(0);

  // Read each new message from the other side once.
  const count = data?.messages.length ?? 0;
  useEffect(() => {
    if (!count || count === spoken.current) return;
    spoken.current = count;
    const last = data.messages[count - 1];
    if (aloud && last.speaker === "them" && !data.feedback) speak(last.text);
  }, [count, aloud, data]);
  useEffect(() => stopSpeaking, []);

  async function send(text) {
    setPending(text);
    setActionError(null);
    try {
      setData(await api.negotiationSay(id, text));
      return true;
    } catch (e) {
      setActionError(e);
      return false;
    } finally {
      setPending(null);
    }
  }

  async function review() {
    stopSpeaking();
    setReviewing(true);
    setActionError(null);
    try {
      setData(await api.negotiationFeedback(id));
    } catch (e) {
      setActionError(e);
    } finally {
      setReviewing(false);
    }
  }

  if (loading) return <Skeleton />;
  if (!data) {
    const gone = error?.code === "negotiation_not_found";
    return <ErrorBanner error={error} onRetry={gone ? undefined : reload} action={gone && <Link href="/negotiate" className="btn-ghost">Start again</Link>} />;
  }

  const messages = pending ? [...data.messages, { speaker: "you", text: pending }] : data.messages;
  const replied = data.messages.some((m) => m.speaker === "you");
  const open = data.status === "open";

  return (
    <div className="mx-auto flex max-w-[720px] flex-col gap-4">
      <PageHeader
        title={data.scenario === "raise" ? "Asking for a raise" : "Negotiating your offer"}
        subtitle={`${data.role} · you want ${data.target_salary.toLocaleString()} ${data.currency}`}
      >
        <Link href="/negotiate" className="btn-ghost">New practice</Link>
      </PageHeader>
      {reviewing ? (
        <AiLoader messages={["Reviewing your negotiation…", "Finding what you could say better…", "Almost ready…"]} />
      ) : (
        <>
          {data.feedback && <Feedback feedback={data.feedback} status={data.status} currency={data.currency} />}
          <div className="flex flex-wrap items-center justify-between gap-2 text-[13px] text-muted">
            <span>
              {data.scenario === "raise" && data.offer === data.current_salary ? "No raise offered yet" : `On the table: ${data.offer.toLocaleString()}`}
              {open && ` · ${data.turns_left} replies left`}
            </span>
            {open && (
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={aloud} onChange={(e) => { setAloud(e.target.checked); if (!e.target.checked) stopSpeaking(); }} />
                Read replies aloud
              </label>
            )}
          </div>
          <Conversation messages={messages} counterpart={data.counterpart} pending={pending !== null} />
          <ErrorBanner error={actionError} />
          {open && <ReplyBox onSend={send} sending={pending !== null} />}
          {!data.feedback && (
            <button type="button" onClick={review} disabled={!replied || pending !== null} className={open ? "btn-ghost" : "btn-primary"}>
              {open ? "End and get feedback" : "Get my feedback"}
            </button>
          )}
        </>
      )}
    </div>
  );
}
