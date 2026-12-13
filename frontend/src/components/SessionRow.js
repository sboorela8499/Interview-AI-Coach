import Link from "next/link";
import { formatDate } from "@/lib/api";
import { DifficultyBadge, Icon, Verdict } from "./ui";

export const sessionHref = (s) =>
  s.status === "completed" ? `/sessions/${s.session_id}` : s.status === "awaiting_report" ? `/interview/${s.session_id}/report` : `/interview/${s.session_id}`;

export default function SessionRow({ session: s, onDelete }) {
  const label = { completed: "View", awaiting_report: "Get report", in_progress: "Resume" }[s.status];
  return (
    <li className="flex flex-wrap items-center gap-3 rounded-md border border-line bg-well px-4 py-3">
      <div className="min-w-0 basis-full sm:flex-1 sm:basis-0">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-semibold">{s.topic}</span>
          <DifficultyBadge level={s.difficulty} />
        </div>
        <p className="text-xs text-muted">
          {formatDate(s.created_at)} · {s.answered} of {s.max_questions} answered
        </p>
      </div>
      {s.status === "completed" && (
        <div className="flex items-center gap-2">
          <span className="font-mono tabular-nums">{s.score}</span>
          <Verdict verdict={s.verdict} />
        </div>
      )}
      <Link href={sessionHref(s)} className="btn-ghost !px-4 !py-1.5 !text-[13px]">{label}</Link>
      {onDelete && (
        <button type="button" onClick={() => onDelete(s)} aria-label={`Delete ${s.topic} session`} title="Delete" className="rounded-full p-2 text-[18px] text-muted hover:bg-raised hover:text-danger-ink">
          <Icon name="delete" />
        </button>
      )}
    </li>
  );
}
