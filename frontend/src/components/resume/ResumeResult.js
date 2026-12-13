import ScoreGauge from "@/components/ScoreGauge";
import { AverageBars } from "@/components/charts";
import { Icon } from "@/components/ui";

const PRIORITY = { High: "bg-danger-soft text-danger-ink", Medium: "bg-warning-soft text-warning-ink", Low: "bg-violet-soft text-violet-ink" };

function Fix({ fix }) {
  return (
    <li className="rounded-md border border-line bg-well px-4 py-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className={`chip ${PRIORITY[fix.priority]}`}>{fix.priority}</span>
        <span className="text-xs text-muted">{fix.section}</span>
      </div>
      <p className="mt-2 font-semibold">{fix.issue}</p>
      <p className="mt-1 text-muted">{fix.fix}</p>
      {fix.before && (
        <p className="mt-3 rounded border border-line px-3 py-2 text-[13px] text-muted"><span className="font-semibold">Now: </span>{fix.before}</p>
      )}
      {fix.after && (
        <p className="mt-2 rounded border border-success/40 bg-success-soft px-3 py-2 text-[13px] text-success-ink"><span className="font-semibold">Try: </span>{fix.after}</p>
      )}
    </li>
  );
}

export default function ResumeResult({ review }) {
  return (
    <div className="flex flex-col gap-4">
      <section className="card grid items-center gap-6 sm:grid-cols-[auto_1fr]">
        <div className="flex flex-col items-center gap-2">
          <ScoreGauge score={review.ats_score} />
          <span className="font-semibold">ATS score</span>
        </div>
        <div>
          <p className="mb-4">{review.summary}</p>
          <AverageBars rows={review.categories.map((c) => ({ name: c.name, average: c.score, title: `${c.name}: ${c.score} out of 100` }))} />
        </div>
      </section>
      {review.strengths.length > 0 && (
        <section className="card">
          <h2 className="mb-4 text-[17px] font-semibold">What works well</h2>
          <ul className="flex flex-col gap-2">
            {review.strengths.map((s, i) => (
              <li key={i} className="flex items-start gap-3"><Icon name="check_circle" className="text-[20px] text-success" /><span>{s}</span></li>
            ))}
          </ul>
        </section>
      )}
      <section className="card">
        <h2 className="text-[17px] font-semibold">Changes to raise your score</h2>
        <p className="mb-4 mt-1 text-[13px] text-muted">
          Most important first. Suggestions only reword what's in your resume. Fill in [placeholders] with real figures, or leave them out.
        </p>
        {review.fixes.length === 0 && <p className="text-muted">No changes suggested.</p>}
        <ol className="flex flex-col gap-3">
          {review.fixes.map((fix, i) => <Fix key={i} fix={fix} />)}
        </ol>
      </section>
      <p className="text-center text-xs text-muted">
        This is an AI estimate. Real applicant tracking systems differ, and also compare your resume with the job description.
      </p>
    </div>
  );
}
