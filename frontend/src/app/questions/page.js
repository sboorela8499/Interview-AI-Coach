"use client";

import { useState } from "react";
import { BookmarkButton, DifficultyBadge, EmptyState, ErrorBanner, PageHeader, Segmented, Skeleton } from "@/components/ui";
import { api, useBookmarks, useLoad } from "@/lib/api";

export default function QuestionBank() {
  const { data, error, loading, reload } = useLoad(api.questions);
  const bookmarks = useBookmarks();
  const [picked, setPicked] = useState("");
  const [difficulty, setDifficulty] = useState("All");
  const [search, setSearch] = useState("");

  const topics = [...new Set((data ?? []).map((q) => q.topic))];
  const topic = topics.includes(picked) ? picked : topics[0];
  const rows = (data ?? []).filter(
    (q) => q.topic === topic && (difficulty === "All" || q.difficulty === difficulty) && q.question.toLowerCase().includes(search.trim().toLowerCase())
  );

  return (
    <>
      <PageHeader title="Past questions" subtitle="Every question the AI has asked you" />
      {loading && <Skeleton />}
      <ErrorBanner error={error} onRetry={reload} />
      <ErrorBanner error={bookmarks.error} />
      {data?.length === 0 && <EmptyState icon="quiz" title="No questions yet" text="Questions appear here after you start an interview." href="/interview/new" action="Start an interview" />}
      {data?.length > 0 && (
        <section className="card">
          <div className="mb-4 flex flex-col gap-3">
            <div className="overflow-x-auto"><Segmented label="Topic" options={topics} value={topic} onChange={setPicked} /></div>
            <div className="flex flex-col gap-3 sm:flex-row">
              <input className="field flex-1 !py-2" type="search" aria-label="Search questions" placeholder="Search questions" value={search} onChange={(e) => setSearch(e.target.value)} />
              <Segmented label="Difficulty" options={["All", "Easy", "Medium", "Hard"]} value={difficulty} onChange={setDifficulty} />
            </div>
          </div>
          {rows.length === 0 && <p className="text-muted">No questions match.</p>}
          <ul className="flex flex-col gap-2">
            {rows.map((q) => (
              <li key={q.question} className="flex items-center gap-3 rounded-md border border-line bg-well px-4 py-2">
                <p className="flex-1 whitespace-pre-line">{q.question}</p>
                <DifficultyBadge level={q.difficulty} />
                <BookmarkButton active={bookmarks.has(q.question)} onClick={() => bookmarks.toggle(q.topic, q.difficulty, q.question)} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
