"use client";

import { useState } from "react";
import { formatDate } from "@/lib/api";

const W = 600;
const H = 220;
const PAD = { left: 32, right: 16, top: 12, bottom: 12 };

/** Single-series score line (0-100) with a crosshair tooltip. */
export function TrendChart({ points }) {
  const [hover, setHover] = useState(null);
  const x = (i) => PAD.left + (points.length === 1 ? 0.5 : i / (points.length - 1)) * (W - PAD.left - PAD.right);
  const y = (v) => PAD.top + (1 - v / 100) * (H - PAD.top - PAD.bottom);
  const onMove = (e) => {
    const box = e.currentTarget.getBoundingClientRect();
    const px = ((e.clientX - box.left) / box.width) * W;
    let best = 0;
    points.forEach((_, i) => {
      if (Math.abs(x(i) - px) < Math.abs(x(best) - px)) best = i;
    });
    setHover(best);
  };
  const p = hover === null ? null : points[hover];
  return (
    <div className="relative">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" onMouseMove={onMove} onMouseLeave={() => setHover(null)} role="img" aria-label="Score of each completed interview, oldest first">
        {[0, 25, 50, 75, 100].map((v) => (
          <g key={v}>
            <line x1={PAD.left} x2={W - PAD.right} y1={y(v)} y2={y(v)} stroke="#26262B" />
            <text x={PAD.left - 8} y={y(v) + 4} textAnchor="end" fontSize="11" fill="#9A9AA6">{v}</text>
          </g>
        ))}
        {p && <line x1={x(hover)} x2={x(hover)} y1={PAD.top} y2={H - PAD.bottom} stroke="#71717A" />}
        <polyline fill="none" stroke="#D9481B" strokeWidth="2" strokeLinejoin="round" points={points.map((d, i) => `${x(i)},${y(d.score)}`).join(" ")} />
        {points.map((d, i) => (
          <circle key={d.session_id} cx={x(i)} cy={y(d.score)} r={hover === i ? 6 : 4} fill="#D9481B" stroke="#141416" strokeWidth="2" />
        ))}
      </svg>
      {p && (
        <div className="pointer-events-none absolute top-0 -translate-x-1/2 whitespace-nowrap rounded border border-line bg-raised px-3 py-1.5 text-xs" style={{ left: `${Math.min(85, Math.max(15, (x(hover) / W) * 100))}%` }}>
          <span className="font-mono">{p.score}</span> · {p.topic} · {formatDate(p.created_at)}
        </div>
      )}
      <p className="text-center text-xs text-muted">Interviews, oldest to newest</p>
    </div>
  );
}

/** Horizontal single-hue bars for average score by category. */
export function AverageBars({ rows }) {
  return (
    <ul className="flex flex-col gap-3">
      {rows.map((r) => (
        <li key={r.name} title={r.title ?? `${r.name}: average ${r.average} from ${r.count} interview(s)`} className="group grid grid-cols-[7.5rem_1fr_2.5rem] items-center gap-3">
          <span className="truncate text-[13px] text-muted group-hover:text-fg">{r.name}</span>
          <span className="h-3 rounded-r bg-track">
            <span className="block h-3 rounded-r bg-primary group-hover:bg-primary-ink" style={{ width: `${r.average}%` }} />
          </span>
          <span className="text-right font-mono text-[13px] tabular-nums">{r.average}</span>
        </li>
      ))}
    </ul>
  );
}
