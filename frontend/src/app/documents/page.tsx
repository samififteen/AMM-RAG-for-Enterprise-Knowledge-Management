"use client";

import { useCallback, useEffect, useState } from "react";
import { useRequireAuth } from "@/lib/use-require-auth";
import * as api from "@/lib/api";
import { TopNav } from "@/components/TopNav";
import { UploadZone } from "@/components/UploadZone";
import { DocumentCard } from "@/components/DocumentCard";
import { DocumentPermissionsPanel } from "@/components/DocumentPermissionsPanel";
import { AlertIcon, FilesIcon, LockIcon } from "@/components/icons";

const POLL_INTERVAL_MS = 1500;

export default function DocumentsPage() {
  const { token, user, isLoading: authLoading } = useRequireAuth();
  const [documents, setDocuments] = useState<api.DocumentRead[]>([]);
  const [isUploading, setIsUploading] = useState(false);
  // 0-100 across the whole batch (or single file) currently uploading,
  // null when idle — drives the UploadZone's determinate bar.
  const [uploadPct, setUploadPct] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [expandedAccessId, setExpandedAccessId] = useState<string | null>(null);

  const isAdmin = user?.role.name === "ADMIN";

  const refresh = useCallback(async () => {
    if (!token) return;
    try {
      setDocuments(await api.listDocuments(token));
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Could not load documents.");
    }
  }, [token]);

  useEffect(() => {
    // Fetch on mount/token-change; `refresh` is also reused from button
    // handlers, so it can't be inlined as an effect-only async closure.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (token) refresh();
  }, [token, refresh]);

  // Poll while anything is still processing, so status/embedding progress
  // shows up without a manual refresh.
  useEffect(() => {
    const hasInFlight = documents.some((d) => d.status === "UPLOADED" || d.status === "PROCESSING");
    if (!hasInFlight) return;
    const interval = setInterval(refresh, POLL_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [documents, refresh]);

  async function handleFiles(files: FileList) {
    if (!token) return;
    setError(null);
    setIsUploading(true);
    setUploadPct(0);
    try {
      const list = Array.from(files);
      for (let i = 0; i < list.length; i++) {
        // Weight each file's bytes into one batch-wide %, so multi-file
        // drops show steady overall movement rather than restarting.
        await api.uploadDocument(token, list[i], (pct) => {
          setUploadPct(Math.round(((i + pct / 100) / list.length) * 100));
        });
      }
      await refresh();
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Upload failed.");
    } finally {
      setIsUploading(false);
      setUploadPct(null);
    }
  }

  async function handleDelete(id: string) {
    if (!token) return;
    setError(null);
    try {
      await api.deleteDocument(token, id);
      setDocuments((prev) => prev.filter((d) => d.id !== id));
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Could not delete that document.");
    }
  }

  async function handleReindex(id: string) {
    if (!token) return;
    setError(null);
    try {
      const updated = await api.reindexDocument(token, id);
      setDocuments((prev) => prev.map((d) => (d.id === id ? updated : d)));
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Could not reindex that document.");
    }
  }

  if (authLoading || !token) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <span className="spinner" />
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col">
      <TopNav />
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-8 sm:px-6">
        <div className="flex animate-rise items-center gap-4">
          <span className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-gradient-to-br from-accent to-mint text-white shadow-glow">
            <FilesIcon size={22} />
          </span>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="font-serif text-2xl font-semibold text-ink">Documents</h1>
              <span className="pill bg-accent-soft text-accent">
                {documents.length} in your knowledge base
              </span>
            </div>
            <p className="mt-1 text-sm text-ink-soft">
              Upload documents to your knowledge base. Only you (or an admin/manager, or a role
              granted access) can see what you upload.
            </p>
          </div>
        </div>

        <div className="mt-6 flex flex-col gap-5">
          <UploadZone onFiles={handleFiles} isUploading={isUploading} progressPct={uploadPct} />

          {error && (
            <div className="flex items-start gap-2 rounded-xl bg-rust-soft px-3.5 py-2.5 text-sm text-rust animate-rise">
              <AlertIcon size={15} className="mt-0.5 shrink-0" />
              {error}
            </div>
          )}

          <div className="flex flex-col gap-2.5">
            {documents.length === 0 ? (
              <div className="card border-dashed py-10 text-center">
                <span className="mx-auto grid h-10 w-10 place-items-center rounded-xl bg-paper text-ink-soft">
                  <FilesIcon size={18} />
                </span>
                <p className="mt-3 text-sm font-medium text-ink">No documents yet</p>
                <p className="mt-1 text-xs text-ink-soft">
                  Upload a PDF, DOCX, spreadsheet, or image to start asking questions about it.
                </p>
              </div>
            ) : (
              documents.map((doc) => (
                <div key={doc.id}>
                  <DocumentCard document={doc} onDelete={handleDelete} onReindex={handleReindex} />
                  {isAdmin && (
                    <div className="pl-2">
                      <button
                        onClick={() => setExpandedAccessId(expandedAccessId === doc.id ? null : doc.id)}
                        className="mt-1.5 flex items-center gap-1.5 text-xs font-semibold text-accent transition-colors hover:text-accent-hover"
                      >
                        <LockIcon size={12} />
                        {expandedAccessId === doc.id ? "Hide access" : "Manage access"}
                      </button>
                      {expandedAccessId === doc.id && (
                        <DocumentPermissionsPanel token={token} documentId={doc.id} />
                      )}
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
