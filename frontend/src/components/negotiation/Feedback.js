import ScoreGauge from "@/components/ScoreGauge";
import { AverageBars } from "@/components/charts";
import { Icon } from "@/components/ui";

const money = (n) => n.toLocaleString(undefined, { maximumFractionDigits: 2 });

function List({ title, items, icon, color }) {
  if (!items.length) return null;
  return (
    <section className="card">
      <h2 className="mb-4 text-[17px] font-semibold">{title}</h2>
      <ul className="flex flex-col gap-2">
        {items.map((s, i) => (
          <li key={i} className="flex items-start gap-3"><Icon name={icon} className={`text-[20px] ${color}`} /><span>{s}</span></li>
        ))}
      </ul>
    </section>
  );
}

export default function Feedback({ feedback, status, currency }) {
  const result = status === "agreed" ? "You agreed" : status === "declined" ? "No deal" : "Best offer reached";
  return (
    <div className="flex flex-col gap-4">
      <section className="card grid items-center gap-6 sm:grid-cols-[auto_1fr]">
        <div className="flex flex-col items-center gap-2">
          <ScoreGauge score={feedback.score} />
          <span className="font-semibold">Negotiation score</span>
        </div>
        <div>
          <p className="mb-4">{feedback.summary}</p>
          <AverageBars rows={feedback.categories.map((c) => ({ name: c.name, average: c.score, title: `${c.name}: ${c.score} out of 100` }))} />
        </div>
      </section>
      <section className="card grid gap-4 text-center sm:grid-cols-3">
        {[
          [result, `${money(feedback.final_salary)}`],
          ["They could have paid", money(feedback.best_possible)],
          ["Of the available increase", `${feedback.captured_percent}%`],
        ].map(([label, value]) => (
          <div key={label}>
            <p className="text-[24px] font-semibold">{value}</p>
            <p className="text-[13px] text-muted">{label}</p>
          </div>
        ))}
        <p className="text-xs text-muted sm:col-span-3">Amounts in {currency}. The budget is made up for this practice.</p>
      </section>
      <List title="What you did well" items={feedback.strengths} icon="check_circle" color="text-success" />
      <List title="What to do better" items={feedback.improvements} icon="arrow_circle_up" color="text-primary" />
      {feedback.moments.length > 0 && (
        <section className="card">
          <h2 className="mb-4 text-[17px] font-semibold">Say it better</h2>
          <ol className="flex flex-col gap-3">
            {feedback.moments.map((m, i) => (
              <li key={i} className="rounded-md border border-line bg-well px-4 py-3">
                <p className="text-[13px] text-muted"><span className="font-semibold">You said: </span>{m.you_said}</p>
                <p className="mt-2 rounded border border-success/40 bg-success-soft px-3 py-2 text-[13px] text-success-ink"><span className="font-semibold">Try: </span>{m.try_instead}</p>
                <p className="mt-2 text-[13px] text-muted">{m.why}</p>
              </li>
            ))}
          </ol>
        </section>
      )}
      <List title="Tactics for next time" items={feedback.next_time} icon="lightbulb" color="text-warning-ink" />
    </div>
  );
}
