"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

export function Icon({ name, className = "" }) {
  return <span className={`icon ${className}`} aria-hidden="true">{name}</span>;
}

export function PageHeader({ title, subtitle, children }) {
  return (
    <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-[28px] font-medium leading-tight">{title}</h1>
        {subtitle && <p className="mt-1 text-muted">{subtitle}</p>}
      </div>
      {children}
    </div>
  );
}

export function DifficultyBadge({ level }) {
  return <span className="chip bg-violet-soft text-violet-ink">{level}</span>;
}

export function Verdict({ verdict }) {
  const pass = verdict === "Pass";
  return (
    <span className={`chip ${pass ? "bg-success-soft text-success-ink" : "bg-danger-soft text-danger-ink"}`}>
      <Icon name={pass ? "check_circle" : "cancel"} className="text-[14px]" />
      {verdict}
    </span>
  );
}

export function ErrorBanner({ error, onRetry, action }) {
  if (!error) return null;
  return (
    <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-danger-line bg-danger-soft px-4 py-3 text-[13px] text-danger-ink">
      <div className="flex items-center gap-3">
        <Icon name="error" className="text-[20px] text-danger" />
        <p>{error.message}</p>
      </div>
      {action}
      {onRetry && (
        <button type="button" onClick={onRetry} className="rounded-full border border-danger-line bg-card px-3.5 py-1.5 font-medium hover:bg-raised">
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ icon, title, text, href, action }) {
  return (
    <div className="card flex flex-col items-center gap-3 py-12 text-center">
      <Icon name={icon} className="text-[36px] text-primary" />
      <h2 className="text-[17px] font-semibold">{title}</h2>
      <p className="max-w-sm text-muted">{text}</p>
      {href && <Link href={href} className="btn-primary mt-2">{action}</Link>}
    </div>
  );
}

export function Skeleton({ rows = 3 }) {
  return (
    <div className="flex flex-col gap-3" aria-busy="true" aria-label="Loading">
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className="h-20 animate-pulse rounded-xl border border-line bg-card" />
      ))}
    </div>
  );
}

const ARCS = ["#D9481B", "#FACC15", "#22C55E", "#8B5CF6"];

/** The "AI is working" state. */
export function AiLoader({ messages }) {
  const [i, setI] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setI((n) => (n + 1) % messages.length), 1800);
    return () => clearInterval(t);
  }, [messages.length]);
  return (
    <div className="card flex flex-col items-center gap-5 py-14 text-center" role="status">
      <svg className="h-28 w-28 -rotate-90" viewBox="0 0 140 140" aria-hidden="true">
        {ARCS.map((color, n) => (
          <circle key={color} className="arc" style={{ animationDelay: `${n * 0.4}s` }} cx="70" cy="70" r="56" fill="none" stroke={color} strokeWidth="12" strokeLinecap="round" strokeDasharray="70 282" strokeDashoffset={-88 * n} />
        ))}
      </svg>
      <p className="text-base text-muted">{messages[i % messages.length]}</p>
      <div className="flex w-full max-w-sm flex-col gap-2" aria-hidden="true">
        <div className="h-3 animate-pulse rounded-full bg-raised" />
        <div className="h-3 w-4/5 animate-pulse self-center rounded-full bg-raised" />
      </div>
    </div>
  );
}

export function Progress({ value, max }) {
  return (
    <div className="h-1.5 w-36 overflow-hidden rounded-full bg-track" role="progressbar" aria-valuenow={value} aria-valuemin={0} aria-valuemax={max}>
      <div className="h-full rounded-full bg-primary transition-all" style={{ width: `${(value / max) * 100}%` }} />
    </div>
  );
}

export function Stages({ current }) {
  return (
    <ol aria-label="Interview stages" className="mx-auto mb-5 flex w-fit gap-1 rounded-full border border-line bg-well p-1">
      {["Setup", "Interview", "Report"].map((s) => (
        <li key={s} aria-current={s === current ? "step" : undefined} className={`rounded-full px-4 py-1.5 text-[13px] font-medium ${s === current ? "bg-raised text-fg" : "text-muted"}`}>
          {s}
        </li>
      ))}
    </ol>
  );
}

export function BookmarkButton({ active, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={active}
      aria-label={active ? "Remove bookmark" : "Bookmark question"}
      title={active ? "Remove bookmark" : "Bookmark question"}
      className={`shrink-0 rounded-full p-2 text-[20px] hover:bg-raised ${active ? "text-primary" : "text-muted"}`}
    >
      <span className="icon" aria-hidden="true" style={{ fontVariationSettings: active ? "'FILL' 1" : "'FILL' 0" }}>bookmark</span>
    </button>
  );
}

export function Segmented({ label, options, value, onChange }) {
  return (
    <div role="radiogroup" aria-label={label} className="flex gap-1.5 rounded-full border border-line bg-well p-1.5">
      {options.map((o) => (
        <button key={o} type="button" role="radio" aria-checked={value === o} onClick={() => onChange(o)} className={`flex-1 whitespace-nowrap rounded-full px-4 py-2 text-[13px] font-medium ${value === o ? "border border-line bg-raised text-fg" : "text-muted hover:text-fg"}`}>
          {o}
        </button>
      ))}
    </div>
  );
}
