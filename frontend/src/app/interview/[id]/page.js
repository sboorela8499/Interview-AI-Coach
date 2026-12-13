"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { Options } from "@/components/Answers";
import { BookmarkButton, DifficultyBadge, ErrorBanner, Progress, Segmented, Skeleton, Stages } from "@/components/ui";
import { api, useBookmarks, useLoad } from "@/lib/api";

const CodeEditor = dynamic(() => import("@/components/CodeEditor"), { ssr: false, loading: () => <Skeleton rows={4} /> });

const LANGUAGE_NAMES = { Python: "python", JavaScript: "javascript", Java: "java" };

function Timer() {
  const [seconds, setSeconds] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setSeconds((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, []);
  return <span className="font-mono text-xs text-muted" title="Time on this page">{Math.floor(seconds / 60)}:{String(seconds % 60).padStart(2, "0")}</span>;
}

// Unsent code survives a page refresh.
const draftKey = (id, number, language) => `code:${id}:${number}:${language}`;
const readDraft = (key) => (typeof window === "undefined" ? null : localStorage.getItem(key));

export default function Practice() {
  const { id } = useParams();
  const { data: s, error, loading, reload, setData } = useLoad(useCallback(() => api.interview(id), [id]));
  const bookmarks = useBookmarks();
  const [choice, setChoice] = useState(null);
  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState(null); // null until the candidate edits
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState(null);
  const [resetCount, setResetCount] = useState(0);
  const submitRef = useRef(null);

  const question = s?.question;
  const number = s?.question_number;
  const isCode = question?.type === "code";
  const key = draftKey(id, number, language);
  const starter = isCode ? question.starter[language] : "";
  const current = code ?? (isCode ? readDraft(key) ?? starter : "");
  const ready = isCode ? current.trim() && current !== starter : choice !== null;

  useEffect(() => {
    const saved = localStorage.getItem("codeLanguage");
    if (Object.values(LANGUAGE_NAMES).includes(saved)) setLanguage(saved);
  }, []);

  function changeLanguage(name) {
    setLanguage(LANGUAGE_NAMES[name]);
    setCode(null);
    localStorage.setItem("codeLanguage", LANGUAGE_NAMES[name]);
  }

  function edit(value) {
    setCode(value);
    localStorage.setItem(key, value);
  }

  function advance(fresh) {
    setData(fresh);
    setChoice(null);
    setCode(null);
  }

  async function send() {
    if (!ready || sending) return;
    setSending(true);
    setSendError(null);
    try {
      await api.answer(id, isCode ? { code: current, language } : { choice });
      advance(await api.interview(id));
    } catch (err) {
      // The answer may have been saved even though the reply was lost.
      const fresh = await api.interview(id).catch(() => null);
      if (fresh && fresh.answered.length > s.answered.length) advance(fresh);
      else setSendError(err);
    } finally {
      setSending(false);
    }
  }
  submitRef.current = send;

  const lost = [error, sendError].some((e) => e?.code === "session_not_found");
  const newInterview = <Link href="/interview/new" className="btn-ghost">New interview</Link>;

  if (loading) return <Skeleton />;
  if (!s) return <ErrorBanner error={error} onRetry={lost ? undefined : reload} action={lost && newInterview} />;

  const last = number === s.max_questions;

  return (
    <div className={`mx-auto flex flex-col gap-4 ${isCode ? "" : "max-w-[720px]"}`}>
      <Stages current="Interview" />
      <div className="card flex flex-wrap items-center justify-between gap-4 !py-3.5">
        <div className="flex items-center gap-2.5">
          <h1 className="text-[17px] font-semibold">{s.topic}</h1>
          <DifficultyBadge level={s.difficulty} />
          <Timer />
        </div>
        <div className="flex flex-col items-end gap-1.5">
          <span className="text-[13px] text-muted tabular-nums">{s.finished ? "All questions answered" : `Question ${number} of ${s.max_questions}`}</span>
          <Progress value={s.answered.length} max={s.max_questions} />
        </div>
      </div>

      {s.finished ? (
        <div className="card flex flex-wrap items-center justify-between gap-4">
          <p className="text-muted">Interview complete. Your answers are ready to be scored.</p>
          <Link href={`/interview/${id}/report`} className="btn-primary">View report</Link>
        </div>
      ) : (
        <form onSubmit={(e) => { e.preventDefault(); send(); }} className={isCode ? "grid gap-4 lg:grid-cols-5" : "flex flex-col gap-4"}>
          <section className={`card ${isCode ? "lg:col-span-2" : ""}`}>
            <div className="flex items-start gap-2">
              <p className="flex-1 whitespace-pre-line break-words text-base">{question.text}</p>
              <BookmarkButton active={bookmarks.has(question.text)} onClick={() => bookmarks.toggle(s.topic, s.difficulty, question.text)} />
            </div>
          </section>

          <section className={`card flex flex-col gap-4 ${isCode ? "lg:col-span-3" : ""}`}>
            {isCode ? (
              <>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <Segmented label="Language" options={Object.keys(LANGUAGE_NAMES)} value={Object.keys(LANGUAGE_NAMES).find((n) => LANGUAGE_NAMES[n] === language)} onChange={changeLanguage} />
                  <button type="button" className="text-[13px] text-muted hover:text-fg" onClick={() => { localStorage.removeItem(key); setCode(starter); setResetCount((n) => n + 1); }}>
                    Reset code
                  </button>
                </div>
                <CodeEditor
                  docKey={`${number}:${resetCount}`}
                  language={language}
                  initialValue={current}
                  onChange={edit}
                  onSubmit={() => submitRef.current()}
                  readOnly={sending || lost}
                />
                <p className="text-xs text-muted">
                  Suggestions appear as you type (Ctrl+Space to open, Enter or Tab to accept). Ctrl/⌘+Enter submits. Code is reviewed by AI, not run.
                </p>
              </>
            ) : (
              <Options key={number} name={`q${number}`} options={question.options} value={choice} onChange={setChoice} disabled={sending || lost} />
            )}
            <ErrorBanner error={sendError} onRetry={lost ? undefined : send} action={lost && newInterview} />
            <ErrorBanner error={bookmarks.error} />
            <button type="submit" className="btn-primary self-end" disabled={!ready || sending || lost}>
              {sending ? "Saving…" : last ? "Submit and finish" : "Submit answer"}
            </button>
          </section>
        </form>
      )}
    </div>
  );
}
