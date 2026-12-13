// Four-segment radial gauge from the report design. Each segment is 25 points.
const COLORS = ["#D9481B", "#FACC15", "#22C55E", "#8B5CF6"];
const SEGMENT = 78;

export default function ScoreGauge({ score, size = 176 }) {
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }} role="img" aria-label={`Score ${score ?? "not available"} out of 100`}>
      <svg className="-rotate-90" width={size} height={size} viewBox="0 0 140 140" aria-hidden="true">
        {COLORS.map((color, i) => {
          const fill = Math.max(0, Math.min(1, ((score ?? 0) - i * 25) / 25));
          return (
            <g key={color} fill="none" strokeWidth="12" strokeLinecap="round">
              <circle cx="70" cy="70" r="56" stroke="#2A2A30" strokeDasharray={`${SEGMENT} 352`} strokeDashoffset={-88 * i} />
              {fill > 0 && <circle cx="70" cy="70" r="56" stroke={color} strokeDasharray={`${SEGMENT * fill} 352`} strokeDashoffset={-88 * i} />}
            </g>
          );
        })}
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-title text-[34px] font-light tabular-nums">{score ?? "–"}</span>
        <span className="text-xs text-muted">out of 100</span>
      </div>
    </div>
  );
}
