"use client";

import { useState } from "react";
import SessionRow from "@/components/SessionRow";
import { EmptyState, ErrorBanner, PageHeader, Skeleton } from "@/components/ui";
import { api, useLoad } from "@/lib/api";

const STATUS = { completed: "Completed", awaiting_report: "Awaiting report", in_progress: "In progress" };

function Filter({ label, value, onChange, options }) {
  return (
    <select aria-label={label} className="field !w-auto !py-2 !text-[13px]" value={value} onChange={(e) => onChange(e.target.value)}>
      <option value="">All {label}</option>
      {options.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
    </select>
  );
}

export default function Sessions() {
  const { data, error, loading, reload, setData } = useLoad(api.sessions);
  const [topic, setTopic] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [status, setStatus] = useState("");
  const [sort, setSort] = useState("newest");
  const [deleteError, setDeleteError] = useState(null);

  async function remove(s) {
    if (!window.confirm(`Delete this ${s.topic} session? This can't be undone.`)) return;
    setDeleteError(null);
    try {
      await api.remove(s.session_id);
      setData(data.filter((x) => x.session_id !== s.session_id));
    } catch (e) {
      setDeleteError(e);
    }
  }

  const rows = (data ?? []).filter((s) => (!topic || s.topic === topic) && (!difficulty || s.difficulty === difficulty) && (!status || s.status === status));
  if (sort === "oldest") rows.reverse();
  if (sort === "score") rows.sort((a, b) => (b.score ?? -1) - (a.score ?? -1));

  return (
    <>
      <PageHeader title="My interview sessions" subtitle="Resume, review or delete past interviews" />
      {loading && <Skeleton />}
      <ErrorBanner error={error} onRetry={reload} />
      <ErrorBanner error={deleteError} />
      {data?.length === 0 && <EmptyState icon="history" title="No sessions yet" text="Your interviews will appear here." href="/interview/new" action="Start your first interview" />}
      {data?.length > 0 && (
        <section className="card">
          <div className="mb-4 flex flex-wrap gap-2">
            <Filter label="topics" value={topic} onChange={setTopic} options={[...new Set(data.map((s) => s.topic))].map((t) => [t, t])} />
            <Filter label="difficulties" value={difficulty} onChange={setDifficulty} options={["Easy", "Medium", "Hard"].map((d) => [d, d])} />
            <Filter label="statuses" value={status} onChange={setStatus} options={Object.entries(STATUS)} />
            <select aria-label="Sort by" className="field !w-auto !py-2 !text-[13px] sm:ml-auto" value={sort} onChange={(e) => setSort(e.target.value)}>
              <option value="newest">Newest first</option>
              <option value="oldest">Oldest first</option>
              <option value="score">Highest score</option>
            </select>
          </div>
          {rows.length === 0 && <p className="text-muted">No sessions match these filters.</p>}
          <ul className="flex flex-col gap-2">
            {rows.map((s) => <SessionRow key={s.session_id} session={s} onDelete={remove} />)}
          </ul>
        </section>
      )}
    </>
  );
}
