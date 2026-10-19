"use client";

import type { DocumentRead } from "@/lib/api";
import { FileIcon, RefreshIcon, TrashIcon, AlertIcon, CheckIcon, ClockIcon } from "@/components/icons";
import { spotlight } from "@/lib/spotlight";

const STATUS_STYLES: Record<string, string> = {
  UPLOADED: "bg-amber-soft text-amber",
  PROCESSING: "bg-amber-soft text-amber",
  COMPLETED: "bg-accent-soft text-accent",
  FAILED: "bg-rust-soft text-rust",
};

const STATUS_ICON: Record<string, typeof CheckIcon> = {
  UPLOADED: ClockIcon,
  PROCESSING: ClockIcon,
  COMPLETED: CheckIcon,
  FAILED: AlertIcon,
};

const EXT_TILES: Record<string, string> = {
  pdf: "from-rust/85 to-rust",
  docx: "from-sky to-sky/75",
  doc: "from-sky to-sky/75",
  xlsx: "from-accent to-mint",
  xls: "from-accent to-mint",
  csv: "from-accent to-mint",
  pptx: "from-amber to-amber/75",
  ppt: "from-amber to-amber/75",
  png: "from-ink-soft to-ink/70",
  jpg: "from-ink-soft to-ink/70",
  jpeg: "from-ink-soft to-ink/70",
};

export function DocumentCard({
  document,
  onDelete,
  onReindex,
}: {
  document: DocumentRead;
  onDelete: (id: string) => void;
  onReindex: (id: string) => void;
}) {
  const ext = document.file_name.split(".").pop()?.toLowerCase() ?? "";
  const tile = EXT_TILES[ext] ?? "from-ink-soft to-ink/70";
  const StatusIcon = STATUS_ICON[document.status] ?? ClockIcon;
  const isProcessing = document.status === "PROCESSING" || document.status === "UPLOADED";

  return (
    <div
      {...spotlight()}
      className="card spotlight-card group flex flex-wrap items-start gap-x-4 gap-y-3 p-4 transition-all hover:-translate-y-0.5 hover:shadow-pop"
    >
      <span
        className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-gradient-to-br ${tile} text-white shadow-soft`}
      >
        <FileIcon size={19} />
      </span>

      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="truncate text-sm font-semibold text-ink">{document.file_name}</span>
          <span
            className={`pill ${STATUS_STYLES[document.status]} ${isProcessing ? "animate-pulse-soft" : ""}`}
          >
            <StatusIcon size={11} />
            {document.status === "COMPLETED" ? "Ready" : document.status}
          </span>
        </div>
        <p className="mt-1 text-xs text-ink-soft">
          <span className="font-medium uppercase">{document.file_type}</span>
          {document.modality && ` · ${document.modality}`}
          {" · "}
          {new Date(document.created_at).toLocaleString()}
        </p>
        {document.error_message && (
          <p className="mt-1.5 flex items-start gap-1.5 text-xs text-rust">
            <AlertIcon size={12} className="mt-0.5 shrink-0" />
            {document.error_message}
          </p>
        )}
        {document.processing_notes && (
          <p className="mt-1.5 text-xs text-amber">{document.processing_notes}</p>
        )}
      </div>

      <div className="flex w-full shrink-0 items-center justify-end gap-2 opacity-70 transition-opacity group-hover:opacity-100 max-sm:opacity-100 sm:w-auto">
        <button
          onClick={() => onReindex(document.id)}
          className="btn btn-ghost btn-sm"
          title="Re-extract and re-embed this document"
        >
          <RefreshIcon size={12} />
          Reindex
        </button>
        <button
          onClick={() => onDelete(document.id)}
          className="btn btn-danger-ghost btn-sm"
          title="Delete this document"
        >
          <TrashIcon size={12} />
          Delete
        </button>
      </div>
    </div>
  );
}
