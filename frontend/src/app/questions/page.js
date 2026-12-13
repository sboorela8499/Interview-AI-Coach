"use client";

import { useState } from "react";
import { BookmarkButton, DifficultyBadge, ErrorBanner, PageHeader, Segmented, Skeleton } from "@/components/ui";
import { api, useBookmarks, useLoad } from "@/lib/api";

export default function QuestionBank() {
  const { data, error, loading, reload } = useLoad(api.questions);
  const bookmarks = useBookmarks();
  const [topic, setTopic] = useState("Python");
  const [difficulty, setDifficulty] = useState("All");
  const [search, setSearch] = useState("");

  const topics = [...new Set((data ?? []).map((q) => q.topic))];
  const rows = (data ?? []).filter(
    (q) => q.topic === topic && (difficulty === "All" || q.difficulty === difficulty) && q.question.toLowerCase().includes(search.trim().toLowerCase())
  );

  return (
    <>
      <PageHeader title="Question bank" subtitle={data ? `${data.length} questions across ${topics.length} topics` : ""} />
      {loading && <Skeleton />}
      <ErrorBanner error={error} onRetry={reload} />
      <ErrorBanner error={bookmarks.error} />
      {data && (
        <section className="card">
          <div className="mb-4 flex flex-col gap-3">
            <div className="overflow-x-auto"><Segmented label="Topic" options={topics} value={topic} onChange={setTopic} /></div>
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
