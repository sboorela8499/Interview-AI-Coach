"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback } from "react";
import { BookmarkButton, DifficultyBadge, ErrorBanner, PageHeader, Skeleton, Stages } from "@/components/ui";
import { api, useBookmarks, useLoad } from "@/lib/api";

export default function Questions() {
  const { id } = useParams();
  const { data: s, error, loading, reload } = useLoad(useCallback(() => api.interview(id), [id]));
  const bookmarks = useBookmarks();

  return (
    <div className="mx-auto max-w-[720px]">
      <Stages current="Interview" />
      {loading && <Skeleton rows={6} />}
      <ErrorBanner error={error} onRetry={error?.code === "session_not_found" ? undefined : reload} action={error?.code === "session_not_found" && <Link href="/interview/new" className="btn-ghost">New interview</Link>} />
      {s && (
        <>
          <PageHeader title="Your questions" subtitle={`${s.topic} · ${s.max_questions} questions`}>
            <DifficultyBadge level={s.difficulty} />
          </PageHeader>
          <ErrorBanner error={bookmarks.error} />
          <ol className="flex flex-col gap-2.5">
            {s.questions.map((q, i) => (
              <li key={q.text} className="card flex items-start gap-3 !p-4">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary-soft font-mono text-xs text-primary-ink">{i + 1}</span>
                <p className="flex-1 whitespace-pre-line break-words pt-0.5">{q.text}</p>
                <BookmarkButton active={bookmarks.has(q.text)} onClick={() => bookmarks.toggle(s.topic, s.difficulty, q.text)} />
              </li>
            ))}
          </ol>
          <Link href={s.finished ? `/interview/${id}/report` : `/interview/${id}`} className="btn-primary mt-5 w-full !py-3.5">
            {s.finished ? "View report" : s.answered.length ? "Continue practice" : "Begin practice"}
          </Link>
        </>
      )}
    </div>
  );
}
