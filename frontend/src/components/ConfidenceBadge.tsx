const STYLES: Record<string, string> = {
  high: "bg-accent-soft text-accent",
  medium: "bg-amber-soft text-amber",
  low: "bg-rust-soft text-rust",
};

const BAR: Record<string, string> = {
  high: "bg-accent",
  medium: "bg-amber",
  low: "bg-rust",
};

const LABELS: Record<string, string> = {
  high: "High confidence",
  medium: "Medium confidence",
  low: "Low confidence",
};

export function ConfidenceBadge({ quality, score }: { quality: string; score: number }) {
  const style = STYLES[quality] ?? STYLES.low;
  const bar = BAR[quality] ?? BAR.low;
  const label = LABELS[quality] ?? quality;
  const pct = Math.round(score * 100);

  return (
    <span
      className={`inline-flex items-center gap-2.5 rounded-xl px-2.5 py-1.5 ${style}`}
      title={`${label} — ${pct}%`}
    >
      <span className="text-xs font-semibold">{label}</span>
      <span className="h-1.5 w-16 overflow-hidden rounded-full bg-black/10">
        <span className={`block h-full rounded-full ${bar}`} style={{ width: `${pct}%` }} />
      </span>
      <span className="text-xs font-bold tabular-nums">{pct}%</span>
    </span>
  );
}
