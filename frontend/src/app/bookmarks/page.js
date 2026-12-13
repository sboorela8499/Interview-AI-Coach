"use client";

import Link from "next/link";
import { useState } from "react";
import { BookmarkButton, DifficultyBadge, EmptyState, ErrorBanner, PageHeader, Skeleton } from "@/components/ui";
import { api, useLoad } from "@/lib/api";

export default function Bookmarks() {
  const { data, error, loading, reload, setData } = useLoad(api.bookmarks);
  const [topic, setTopic] = useState("");
  const [removeError, setRemoveError] = useState(null);

  async function remove(b) {
    setRemoveError(null);
    try {
      await api.removeBookmark(b.id);
      setData(data.filter((x) => x.id !== b.id));
    } catch (e) {
      setRemoveError(e);
    }
  }

  const topics = [...new Set((data ?? []).map((b) => b.topic))];
  const shown = topic && topics.includes(topic) ? [topic] : topics;

  return (
    <>
      <PageHeader title="Bookmarks" subtitle="Questions you saved">
        {topics.length > 1 && (
          <select aria-label="Filter by topic" className="field !w-auto !py-2 !text-[13px]" value={topic} onChange={(e) => setTopic(e.target.value)}>
            <option value="">All topics</option>
            {topics.map((t) => <option key={t} value={t}>{t}</option>)}
          </select>
        )}
      </PageHeader>
      {loading && <Skeleton />}
      <ErrorBanner error={error} onRetry={reload} />
      <ErrorBanner error={removeError} />
      {data?.length === 0 && <EmptyState icon="bookmark" title="No bookmarks yet" text="Save questions during an interview or from your past questions." href="/questions" action="See past questions" />}
      {shown.map((t) => (
        <section key={t} className="card mb-4">
          <div className="mb-3 flex items-center justify-between gap-3">
            <h2 className="text-[17px] font-semibold">{t}</h2>
            <Link href={`/interview/new?topic=${encodeURIComponent(t)}`} className="btn-ghost !px-4 !py-1.5 !text-[13px]">Practise this topic</Link>
          </div>
          <ul className="flex flex-col gap-2">
            {data.filter((b) => b.topic === t).map((b) => (
              <li key={b.id} className="flex items-center gap-3 rounded-md border border-line bg-well px-4 py-2">
                <p className="flex-1 whitespace-pre-line">{b.question}</p>
                <DifficultyBadge level={b.difficulty} />
                <BookmarkButton active onClick={() => remove(b)} />
              </li>
            ))}
          </ul>
        </section>
      ))}
    </>
  );
}
