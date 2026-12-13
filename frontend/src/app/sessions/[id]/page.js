"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback } from "react";
import { Options } from "@/components/Answers";
import ReportView from "@/components/ReportView";
import { BookmarkButton, DifficultyBadge, ErrorBanner, PageHeader, Skeleton } from "@/components/ui";
import { api, formatDate, useBookmarks, useLoad } from "@/lib/api";

export default function SessionReview() {
  const { id } = useParams();
  const { data: s, error, loading, reload } = useLoad(useCallback(() => api.interview(id), [id]));
  const bookmarks = useBookmarks();

  if (loading) return <Skeleton />;
  if (!s) return <ErrorBanner error={error} onRetry={error?.code === "session_not_found" ? undefined : reload} action={<Link href="/sessions" className="btn-ghost">My sessions</Link>} />;

  return (
    <div className="mx-auto max-w-[720px]">
      <PageHeader title={s.topic} subtitle={formatDate(s.created_at)}>
        <div className="flex items-center gap-3">
          <DifficultyBadge level={s.difficulty} />
          <Link href={`/interview/new?topic=${encodeURIComponent(s.topic)}&difficulty=${s.difficulty}`} className="btn-primary">Practise again</Link>
        </div>
      </PageHeader>
      {s.report ? (
        <ReportView report={s.report} />
      ) : (
        <div className="card flex flex-wrap items-center justify-between gap-3">
          <p className="text-muted">This interview has no report yet.</p>
          <Link href={s.finished ? `/interview/${id}/report` : `/interview/${id}`} className="btn-ghost">{s.finished ? "Get report" : "Resume"}</Link>
        </div>
      )}
      <h2 className="mb-3 mt-6 text-[17px] font-semibold">Your answers</h2>
      <ErrorBanner error={bookmarks.error} />
      {s.answered.length === 0 && <p className="text-muted">Nothing answered yet.</p>}
      <div className="flex flex-col gap-2">
        {s.answered.map((qa, i) => (
          <div key={qa.question.text} className="card flex items-start gap-2 !p-4">
            <details className="min-w-0 flex-1">
              <summary className="cursor-pointer whitespace-pre-line">
                {i + 1}. {qa.question.text}
                {qa.correct_choice !== null && (
                  <span className={`chip ml-2 ${qa.choice === qa.correct_choice ? "bg-success-soft text-success-ink" : "bg-danger-soft text-danger-ink"}`}>
                    {qa.choice === qa.correct_choice ? "Correct" : "Incorrect"}
                  </span>
                )}
              </summary>
              <div className="mt-3">
                {qa.question.type === "mcq" ? (
                  <>
                    <Options name={`review${i}`} options={qa.question.options} value={qa.choice} correct={qa.correct_choice} />
                    {qa.explanation && <p className="mt-3 text-[13px] text-muted">{qa.explanation}</p>}
                  </>
                ) : (
                  <>
                    <p className="mb-1 text-xs text-muted">{qa.language}</p>
                    <pre className="overflow-x-auto rounded-md border border-line bg-well p-4 font-mono text-[13px]">{qa.code}</pre>
                  </>
                )}
              </div>
            </details>
            <BookmarkButton active={bookmarks.has(qa.question.text)} onClick={() => bookmarks.toggle(s.topic, s.difficulty, qa.question.text)} />
          </div>
        ))}
      </div>
    </div>
  );
}
