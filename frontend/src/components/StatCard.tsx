import type { ReactNode } from "react";
import { BarsIcon } from "@/components/icons";
import { CountUp } from "@/components/CountUp";
import { spotlight } from "@/lib/spotlight";

export function StatCard({
  label,
  value,
  tone,
  icon,
}: {
  label: string;
  value: string | number;
  tone?: "rust" | "amber";
  icon?: ReactNode;
}) {
  const valueColor = tone === "rust" ? "text-rust" : tone === "amber" ? "text-amber" : "text-ink";
  const tile =
    tone === "rust"
      ? "from-rust/90 to-rust/60"
      : tone === "amber"
        ? "from-amber to-amber/70"
        : "from-accent to-mint";

  return (
    <div
      {...spotlight()}
      className="card spotlight-card flex items-center gap-3.5 p-4 transition-all hover:-translate-y-0.5 hover:shadow-pop"
    >
      <span className={`grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-gradient-to-br ${tile} text-white shadow-soft`}>
        {icon ?? <BarsIcon size={17} />}
      </span>
      <div className="min-w-0">
        <p className="truncate text-[11px] font-semibold uppercase tracking-wider text-ink-soft">{label}</p>
        <p className={`mt-0.5 font-serif text-2xl font-semibold leading-none ${valueColor}`}>
          {typeof value === "number" ? <CountUp value={value} /> : value}
        </p>
      </div>
    </div>
  );
}
