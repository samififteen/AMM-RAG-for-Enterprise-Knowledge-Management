import type { CitationRead } from "@/lib/api";
import { FileIcon } from "@/components/icons";

function locationLabel(c: CitationRead): string | null {
  if (c.page_number != null) return `Page ${c.page_number}`;
  if (c.slide_number != null) return `Slide ${c.slide_number}`;
  if (c.sheet_name) return `Sheet: ${c.sheet_name}${c.cell_range ? ` — ${c.cell_range}` : ""}`;
  return c.section;
}

export function CitationList({ citations }: { citations: CitationRead[] }) {
  if (citations.length === 0) return null;
  return (
    <div className="mt-3 border-t border-line pt-3">
      <span className="eyebrow">Sources · {citations.length}</span>
      <ol className="mt-2 flex flex-col gap-1.5">
        {citations.map((c) => {
          const location = locationLabel(c);
          const pct = Math.round(c.score * 100);
          return (
            <li
              key={c.chunk_id}
              className="flex items-center gap-2.5 rounded-xl border border-transparent bg-paper px-2.5 py-1.5 transition-colors hover:border-line hover:bg-surface"
            >
              <span className="grid h-5 w-5 shrink-0 place-items-center rounded-md bg-gradient-to-br from-accent to-mint text-[10px] font-bold text-white">
                {c.number}
              </span>
              <span className="min-w-0 flex-1 truncate text-xs">
                <span className="font-semibold text-ink">{c.file_name}</span>
                {location && <span className="text-ink-soft"> · {location}</span>}
              </span>
              <span className="flex shrink-0 items-center gap-1 text-[11px] font-semibold text-accent">
                <FileIcon size={11} className="opacity-70" />
                {pct}%
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
