"use client";

import { useCallback, useEffect, useState } from "react";
import { useRequireAuth } from "@/lib/use-require-auth";
import * as api from "@/lib/api";
import { TopNav } from "@/components/TopNav";
import { StatCard } from "@/components/StatCard";
import {
  AlertIcon,
  CheckIcon,
  ChatIcon,
  ClockIcon,
  FilesIcon,
  ShieldIcon,
  UsersIcon,
} from "@/components/icons";

const ROLE_OPTIONS = ["ADMIN", "MANAGER", "EMPLOYEE", "HR", "FINANCE", "VIEWER"];

function SectionTitle({ children, hint }: { children: React.ReactNode; hint?: string }) {
  return (
    <div className="mb-3 flex items-baseline justify-between gap-3">
      <h2 className="eyebrow">{children}</h2>
      {hint && <span className="text-xs text-ink-soft">{hint}</span>}
    </div>
  );
}

function BarList({ items, unit }: { items: { key: string; label: string; count: number }[]; unit?: string }) {
  const max = Math.max(...items.map((i) => i.count), 1);
  return (
    <ul className="flex flex-col gap-2.5">
      {items.map((item) => (
        <li key={item.key}>
          <div className="flex items-baseline justify-between gap-3 text-sm">
            <span className="truncate text-ink">{item.label}</span>
            <span className="shrink-0 text-xs font-semibold tabular-nums text-ink-soft">
              {item.count}
              {unit}
            </span>
          </div>
          <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-line">
            <div
              className="h-full rounded-full bg-gradient-to-r from-accent to-mint"
              style={{ width: `${Math.max(6, (item.count / max) * 100)}%` }}
            />
          </div>
        </li>
      ))}
    </ul>
  );
}

export default function AdminPage() {
  const { token, user, isLoading: authLoading } = useRequireAuth();

  const [stats, setStats] = useState<api.AdminStatsRead | null>(null);
  const [users, setUsers] = useState<api.AdminUserRead[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refresh = useCallback(async () => {
    if (!token) return;
    setError(null);
    try {
      const [statsRes, usersRes] = await Promise.all([
        api.getAdminStats(token),
        api.listAdminUsers(token),
      ]);
      setStats(statsRes);
      setUsers(usersRes);
    } catch (err) {
      setError(
        err instanceof api.ApiError && err.status === 403
          ? "You need ADMIN access to view this page."
          : "Could not load admin data."
      );
    } finally {
      setIsLoading(false);
    }
  }, [token]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    if (token) refresh();
  }, [token, refresh]);

  async function handleRoleChange(userId: string, role: string) {
    if (!token) return;
    setError(null);
    try {
      const updated = await api.changeUserRole(token, userId, role);
      setUsers((prev) => prev.map((u) => (u.id === userId ? updated : u)));
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Could not change that user's role.");
    }
  }

  if (authLoading || !token || isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <span className="spinner" />
      </div>
    );
  }

  if (error && !stats) {
    return (
      <div className="flex min-h-screen flex-col">
        <TopNav />
        <main className="mx-auto flex w-full max-w-2xl flex-1 items-start px-6 py-8">
          <div className="card flex w-full items-start gap-2 border-rust/30 bg-rust-soft px-4 py-3.5 text-sm text-rust">
            <AlertIcon size={16} className="mt-0.5 shrink-0" />
            {error}
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col">
      <TopNav />
      <main className="mx-auto w-full max-w-4xl flex-1 px-4 py-8 sm:px-6">
        <div className="flex animate-rise items-center gap-4">
          <span className="grid h-12 w-12 shrink-0 place-items-center rounded-2xl bg-gradient-to-br from-ink to-accent text-white shadow-glow">
            <ShieldIcon size={22} />
          </span>
          <div>
            <h1 className="font-serif text-2xl font-semibold text-ink">Admin</h1>
            <p className="mt-1 text-sm text-ink-soft">
              Platform-wide usage, ingestion health, and user role management.
            </p>
          </div>
        </div>

        {error && (
          <div className="mt-6 flex items-start gap-2 rounded-xl bg-rust-soft px-3.5 py-2.5 text-sm text-rust animate-rise">
            <AlertIcon size={15} className="mt-0.5 shrink-0" />
            {error}
          </div>
        )}

        <div className="mt-6 flex flex-col gap-8">
          {stats && (
            <>
              <section>
                <SectionTitle>Overview</SectionTitle>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  <StatCard label="Documents" value={stats.total_documents} icon={<FilesIcon size={17} />} />
                  <StatCard label="Users" value={stats.total_users} icon={<UsersIcon size={17} />} />
                  <StatCard label="Queries" value={stats.total_queries} icon={<ChatIcon size={17} />} />
                  <StatCard
                    label="Avg. confidence"
                    value={stats.average_confidence != null ? `${Math.round(stats.average_confidence * 100)}%` : "—"}
                    icon={<CheckIcon size={17} />}
                  />
                  <StatCard
                    label="Low-confidence queries"
                    value={stats.low_confidence_queries}
                    tone="amber"
                    icon={<ClockIcon size={17} />}
                  />
                  <StatCard
                    label="Failed ingestion jobs"
                    value={stats.failed_ingestion_jobs}
                    tone="rust"
                    icon={<AlertIcon size={17} />}
                  />
                </div>
              </section>

              <section>
                <SectionTitle hint="live ingestion state">Document ingestion status</SectionTitle>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(stats.document_status_breakdown).map(([statusName, count]) => (
                    <span
                      key={statusName}
                      className="pill border border-line bg-surface px-3 py-1.5 text-xs text-ink-soft shadow-soft"
                    >
                      <span className="h-1.5 w-1.5 rounded-full bg-mint" />
                      {statusName}
                      <span className="font-bold text-ink">{count}</span>
                    </span>
                  ))}
                </div>
              </section>

              <div className="grid gap-6 sm:grid-cols-2">
                {/* min-w-0: without it, long document filenames set the grid
                    item's min-content and push a horizontal scrollbar on
                    narrow screens instead of truncating. */}
                <section className="card min-w-0 p-4">
                  <SectionTitle>Most queried documents</SectionTitle>
                  {stats.most_queried_documents.length === 0 ? (
                    <p className="text-sm text-ink-soft">No queries with citations yet.</p>
                  ) : (
                    <BarList
                      items={stats.most_queried_documents.map((d) => ({
                        key: d.document_id,
                        label: d.file_name,
                        count: d.count,
                      }))}
                      unit="×"
                    />
                  )}
                </section>

                <section className="card min-w-0 p-4">
                  <SectionTitle>Most used modalities</SectionTitle>
                  {stats.most_used_modalities.length === 0 ? (
                    <p className="text-sm text-ink-soft">No queries logged yet.</p>
                  ) : (
                    <BarList
                      items={stats.most_used_modalities.map((m) => ({
                        key: m.modality,
                        label: m.modality,
                        count: m.count,
                      }))}
                    />
                  )}
                </section>
              </div>

              <section>
                <SectionTitle hint="AMM-RAG pipeline">Agent execution</SectionTitle>
                {stats.agent_execution_stats.length === 0 ? (
                  <div className="card border-dashed p-6 text-center text-sm text-ink-soft">
                    No agent runs recorded yet — ask a question via the Adaptive pipeline in Chat.
                  </div>
                ) : (
                  <div className="card overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead>
                        <tr className="border-b border-line bg-paper/70 text-xs">
                          <th className="px-4 py-2.5 font-semibold text-ink-soft">Agent</th>
                          <th className="px-4 py-2.5 font-semibold text-ink-soft">Avg latency</th>
                          <th className="px-4 py-2.5 font-semibold text-ink-soft">Completed</th>
                          <th className="px-4 py-2.5 font-semibold text-ink-soft">Failed</th>
                        </tr>
                      </thead>
                      <tbody>
                        {stats.agent_execution_stats.map((a) => (
                          <tr
                            key={a.agent_name}
                            className="border-b border-line/70 transition-colors last:border-0 hover:bg-accent-soft/40"
                          >
                            <td className="px-4 py-2.5">
                              <span className="flex items-center gap-2 font-medium text-ink">
                                <span className="h-1.5 w-1.5 rounded-full bg-gradient-to-br from-accent to-mint" />
                                {a.agent_name}
                              </span>
                            </td>
                            <td className="px-4 py-2.5 tabular-nums text-ink-soft">
                              {Math.round(a.avg_latency_ms)}ms
                            </td>
                            <td className="px-4 py-2.5 tabular-nums text-accent">{a.completed_count}</td>
                            <td className="px-4 py-2.5 tabular-nums text-rust">{a.failed_count || "—"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            </>
          )}

          <section>
            <SectionTitle hint={`${users.length} registered`}>Users</SectionTitle>
            <div className="card overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-line bg-paper/70 text-xs">
                    <th className="px-4 py-2.5 font-semibold text-ink-soft">Name</th>
                    <th className="px-4 py-2.5 font-semibold text-ink-soft">Email</th>
                    <th className="px-4 py-2.5 font-semibold text-ink-soft">Department</th>
                    <th className="px-4 py-2.5 font-semibold text-ink-soft">Role</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((u) => {
                    const isSelf = u.id === user?.id;
                    return (
                      <tr
                        key={u.id}
                        className="border-b border-line/70 transition-colors last:border-0 hover:bg-accent-soft/40"
                      >
                        <td className="px-4 py-2.5">
                          <span className="flex items-center gap-2.5">
                            <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-gradient-to-br from-accent to-mint text-[10px] font-bold text-white">
                              {(u.full_name || u.email)
                                .trim()
                                .split(/[\s@._-]+/)
                                .filter(Boolean)
                                .slice(0, 2)
                                .map((p) => p[0])
                                .join("")
                                .toUpperCase()}
                            </span>
                            <span className="font-medium text-ink">{u.full_name}</span>
                            {isSelf && <span className="pill bg-paper text-ink-soft">you</span>}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 text-ink-soft">{u.email}</td>
                        <td className="px-4 py-2.5 text-ink-soft">{u.department || "—"}</td>
                        <td className="px-4 py-2.5">
                          <select
                            value={u.role.name}
                            onChange={(e) => handleRoleChange(u.id, e.target.value)}
                            disabled={isSelf}
                            title={isSelf ? "You can't change your own role" : `Change ${u.full_name}'s role`}
                            className="select cursor-pointer rounded-lg border border-line bg-surface pl-2 py-1 text-xs font-medium text-ink outline-none focus:border-accent disabled:cursor-not-allowed disabled:opacity-50"
                          >
                            {ROLE_OPTIONS.map((r) => (
                              <option key={r} value={r}>{r}</option>
                            ))}
                          </select>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      </main>
    </div>
  );
}
