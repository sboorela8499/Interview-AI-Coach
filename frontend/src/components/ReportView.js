import ScoreGauge from "./ScoreGauge";
import { Icon, Verdict } from "./ui";

const DOTS = ["bg-violet", "bg-primary", "bg-warning", "bg-success"];

function List({ title, items, icon, color }) {
  return (
    <section className="card">
      <h2 className="mb-4 text-[17px] font-semibold">{title}</h2>
      {items.length === 0 && <p className="text-muted">Nothing listed.</p>}
      <ul className="flex flex-col gap-2.5">
        {items.map((text, i) => (
          <li key={i} className="flex items-start gap-3 rounded-md border border-line bg-well px-4 py-3">
            <Icon name={icon} className={`text-[20px] ${color}`} />
            <span>{text}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function ReportView({ report }) {
  return (
    <div className="flex flex-col gap-4">
      <section className="card flex flex-col items-center gap-4">
        <ScoreGauge score={report.score} />
        <Verdict verdict={report.verdict} />
      </section>
      <div className="grid gap-4 md:grid-cols-2">
        <List title="Strengths" items={report.strengths} icon="check_circle" color="text-success" />
        <List title="Things to improve" items={report.improvements} icon="lightbulb" color="text-warning" />
      </div>
      <section className="card">
        <h2 className="mb-4 text-[17px] font-semibold">Topics to revise</h2>
        <div className="flex flex-wrap gap-2">
          {report.revise_topics.map((t, i) => (
            <span key={i} className="inline-flex items-center gap-2 rounded-full border border-line bg-well px-3.5 py-1.5 text-[13px]">
              <span className={`h-1.5 w-1.5 rounded-full ${DOTS[i % DOTS.length]}`} aria-hidden="true" />
              {t}
            </span>
          ))}
        </div>
      </section>
    </div>
  );
}
