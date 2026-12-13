"use client";

import { AverageBars, TrendChart } from "@/components/charts";
import { EmptyState, ErrorBanner, PageHeader, Skeleton } from "@/components/ui";
import { api, formatDate, useLoad } from "@/lib/api";

export default function Performance() {
  const { data: s, error, loading, reload } = useLoad(api.stats);
  const header = <PageHeader title="Performance" subtitle="How your scores are moving" />;
  if (loading) return <>{header}<Skeleton /></>;
  if (error) return <>{header}<ErrorBanner error={error} onRetry={reload} /></>;
  if (!s.completed) return <>{header}<EmptyState icon="monitoring" title="No data yet" text="Finish an interview and get its report to see your progress." href="/interview/new" action="Start an interview" /></>;

  return (
    <>
      {header}
      <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
        {[["Average score", s.average_score], ["Best score", s.best_score], ["Pass rate", `${s.pass_rate}%`], ["Day streak", s.streak_days]].map(([label, value]) => (
          <div key={label} className="card">
            <p className="text-[13px] text-muted">{label}</p>
            <p className="mt-1 font-title text-3xl font-light tabular-nums">{value}</p>
          </div>
        ))}
      </div>
      <section className="card mt-4">
        <h2 className="mb-4 text-[17px] font-semibold">Score trend</h2>
        <TrendChart points={s.trend} />
        <details className="mt-3 text-[13px]">
          <summary className="cursor-pointer text-muted">View as table</summary>
          <table className="mt-2 w-full text-left">
            <thead className="text-muted"><tr><th className="py-1">Date</th><th>Topic</th><th className="text-right">Score</th></tr></thead>
            <tbody>
              {s.trend.map((p) => (
                <tr key={p.session_id} className="border-t border-line"><td className="py-1">{formatDate(p.created_at)}</td><td>{p.topic}</td><td className="text-right font-mono">{p.score}</td></tr>
              ))}
            </tbody>
          </table>
        </details>
      </section>
      <div className="mt-4 grid gap-4 md:grid-cols-2">
        <section className="card">
          <h2 className="mb-4 text-[17px] font-semibold">Average score by topic</h2>
          <AverageBars rows={s.by_topic} />
        </section>
        <section className="card">
          <h2 className="mb-4 text-[17px] font-semibold">Average score by difficulty</h2>
          <AverageBars rows={["Easy", "Medium", "Hard"].map((d) => s.by_difficulty.find((r) => r.name === d)).filter(Boolean)} />
        </section>
      </div>
      <section className="card mt-4">
        <h2 className="mb-4 text-[17px] font-semibold">Most frequent topics to revise</h2>
        <div className="flex flex-wrap gap-2">
          {s.revise_topics.map((t) => <span key={t} className="rounded-full border border-line bg-well px-3 py-1.5 text-[13px]">{t}</span>)}
        </div>
      </section>
    </>
  );
}
