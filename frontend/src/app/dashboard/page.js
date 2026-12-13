"use client";

import Link from "next/link";
import ScoreGauge from "@/components/ScoreGauge";
import SessionRow, { sessionHref } from "@/components/SessionRow";
import { ErrorBanner, PageHeader, Skeleton } from "@/components/ui";
import { api, useLoad } from "@/lib/api";

const load = () => Promise.all([api.stats(), api.sessions()]);

function Stat({ label, value }) {
  return (
    <div className="card">
      <p className="text-[13px] text-muted">{label}</p>
      <p className="mt-1 font-title text-3xl font-light tabular-nums">{value}</p>
    </div>
  );
}

export default function Dashboard() {
  const { data, error, loading, reload } = useLoad(load);
  if (loading) return <Skeleton />;
  if (error) return <ErrorBanner error={error} onRetry={reload} />;
  const [stats, sessions] = data;
  const open = sessions.find((s) => s.status !== "completed");
  return (
    <>
      <PageHeader title="Dashboard" subtitle="Your practice at a glance">
        <Link href="/interview/new" className="btn-primary">New interview</Link>
      </PageHeader>
      <div className="grid gap-4 md:grid-cols-3">
        <section className="card relative overflow-hidden md:col-span-2">
          <div className="pointer-events-none absolute -right-12 -top-16 h-52 w-52 rounded-full bg-primary/25 blur-3xl" aria-hidden="true" />
          <p className="text-muted">Average score</p>
          <p className="mt-2 font-title text-7xl font-light tabular-nums">{stats.average_score ?? "–"}<span className="text-2xl text-muted"> / 100</span></p>
          <p className="mt-2 text-[13px] text-muted">{stats.completed ? `Across ${stats.completed} completed interview(s)` : "Finish an interview to see your score."}</p>
        </section>
        <section className="card flex flex-col items-center gap-2">
          <h2 className="self-start text-[17px] font-semibold">Best score</h2>
          <ScoreGauge score={stats.best_score} size={140} />
        </section>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
        <Stat label="Interviews" value={stats.total_sessions} />
        <Stat label="Questions answered" value={stats.questions_answered ?? "–"} />
        <Stat label="Pass rate" value={stats.pass_rate === null ? "–" : `${stats.pass_rate}%`} />
        <Stat label="Day streak" value={stats.streak_days} />
      </div>
      {open && (
        <section className="card mt-4 flex flex-wrap items-center justify-between gap-3 !border-primary/40">
          <div>
            <h2 className="text-[17px] font-semibold">Pick up where you left off</h2>
            <p className="text-muted">{open.topic} · {open.difficulty} · {open.answered} of {open.max_questions} answered</p>
          </div>
          <Link href={sessionHref(open)} className="btn-primary">Resume interview</Link>
        </section>
      )}
      <div className="mt-4 grid gap-4 md:grid-cols-3">
        <section className="card md:col-span-2">
          <h2 className="mb-4 text-[17px] font-semibold">Recent sessions</h2>
          {sessions.length === 0 && <p className="text-muted">No sessions yet.</p>}
          <ul className="flex flex-col gap-2">
            {sessions.slice(0, 4).map((s) => <SessionRow key={s.session_id} session={s} />)}
          </ul>
        </section>
        <section className="card">
          <h2 className="mb-4 text-[17px] font-semibold">Topics to revise</h2>
          {stats.revise_topics.length === 0 && <p className="text-muted">Your reports will suggest topics here.</p>}
          <div className="flex flex-wrap gap-2">
            {stats.revise_topics.map((t) => <span key={t} className="rounded-full border border-line bg-well px-3 py-1.5 text-[13px]">{t}</span>)}
          </div>
        </section>
      </div>
    </>
  );
}
