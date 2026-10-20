"use client";

import { useCallback, useRef, useState } from "react";
import { UploadIcon } from "@/components/icons";
import { spotlight } from "@/lib/spotlight";

export function UploadZone({
  onFiles,
  isUploading,
  progressPct,
}: {
  onFiles: (files: FileList) => void;
  isUploading: boolean;
  /** 0-100 bytes-transported percentage, null before the first progress event. */
  progressPct: number | null;
}) {
  const [isDragOver, setIsDragOver] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setIsDragOver(false);
      if (e.dataTransfer.files.length > 0) onFiles(e.dataTransfer.files);
    },
    [onFiles]
  );

  return (
    <div
      {...spotlight()}
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragOver(true);
      }}
      onDragLeave={() => setIsDragOver(false)}
      onDrop={handleDrop}
      onClick={() => inputRef.current?.click()}
      className={`card spotlight-card group flex cursor-pointer flex-col items-center justify-center gap-2 border-2 border-dashed px-6 py-9 text-center transition-all ${
        isDragOver
          ? "-translate-y-0.5 border-accent bg-accent-soft/70 shadow-glow"
          : "border-line hover:border-accent/50 hover:bg-accent-soft/30"
      }`}
    >
      <input
        ref={inputRef}
        type="file"
        multiple
        className="hidden"
        accept=".pdf,.docx,.pptx,.xlsx,.txt,.md,.png,.jpg,.jpeg"
        onChange={(e) => e.target.files && onFiles(e.target.files)}
      />
      <span
        className={`grid h-11 w-11 place-items-center rounded-2xl text-white transition-transform ${
          isDragOver ? "scale-110 bg-gradient-to-br from-accent to-mint" : "bg-gradient-to-br from-accent to-mint shadow-glow"
        } group-hover:-translate-y-0.5`}
      >
        {isUploading ? (
          <span className="h-4.5 w-4.5 animate-spin-slow rounded-full border-2 border-white/40 border-t-white" />
        ) : (
          <UploadIcon size={20} />
        )}
      </span>
      <p className="mt-1 text-sm font-semibold text-ink">
        {isUploading
          ? progressPct != null
            ? `Uploading… ${progressPct}%`
            : "Uploading…"
          : "Drop files here, or click to browse"}
      </p>
      <p className="text-xs text-ink-soft">PDF · DOCX · PPTX · XLSX · TXT · MD · PNG · JPG — up to 50 MB</p>
      {isUploading && (
        <div
          role="progressbar"
          aria-valuenow={progressPct ?? undefined}
          aria-valuemin={0}
          aria-valuemax={100}
          aria-label="Uploading files"
          className="mt-1.5 h-1.5 w-40 overflow-hidden rounded-full bg-accent-soft"
        >
          {progressPct != null ? (
            <div className="progress-fill h-full rounded-full" style={{ width: `${progressPct}%` }} />
          ) : (
            // No progress event yet (very first bytes) — swept bar keeps
            // the wait honest without claiming a number we don't have.
            <div className="progress-indeterminate h-full w-full rounded-full" />
          )}
        </div>
      )}
    </div>
  );
}
