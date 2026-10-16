"use client";

import { useCallback, useEffect, useState } from "react";
import * as api from "@/lib/api";
import { LockIcon, PlusIcon } from "@/components/icons";

const GRANTABLE_ROLES = ["MANAGER", "HR", "FINANCE", "VIEWER"];

export function DocumentPermissionsPanel({ token, documentId }: { token: string; documentId: string }) {
  const [permissions, setPermissions] = useState<api.DocumentPermissionRead[]>([]);
  const [selectedRole, setSelectedRole] = useState(GRANTABLE_ROLES[0]);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      setPermissions(await api.listDocumentPermissions(token, documentId));
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Could not load access grants.");
    }
  }, [token, documentId]);

  useEffect(() => {
    // `refresh` is also reused by the grant/revoke handlers, so the
    // set-state-in-effect rule's suggested inline closure doesn't apply
    // (same pattern as the documents/chat/admin pages).
    // eslint-disable-next-line react-hooks/set-state-in-effect
    refresh();
  }, [refresh]);

  async function handleGrant() {
    setError(null);
    try {
      await api.grantDocumentPermission(token, documentId, selectedRole);
      await refresh();
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Could not grant access.");
    }
  }

  async function handleRevoke(permissionId: string) {
    setError(null);
    try {
      await api.revokeDocumentPermission(token, documentId, permissionId);
      await refresh();
    } catch (err) {
      setError(err instanceof api.ApiError ? err.message : "Could not revoke access.");
    }
  }

  return (
    <div className="card animate-rise mt-2 p-3.5">
      <p className="flex items-center gap-1.5 text-xs font-semibold text-ink">
        <LockIcon size={13} className="text-accent" />
        Additional roles with access
      </p>
      {error && <p className="mt-1.5 text-xs text-rust">{error}</p>}

      <div className="mt-2.5 flex flex-wrap gap-1.5">
        {permissions.length === 0 && (
          <span className="text-xs text-ink-soft">Owner only, so far.</span>
        )}
        {permissions.map((p) => (
          <span
            key={p.id}
            className="flex items-center gap-1 rounded-lg bg-accent-soft py-0.5 pl-2 pr-1 text-xs font-medium text-accent"
          >
            {p.role}
            <button
              onClick={() => handleRevoke(p.id)}
              className="grid h-4 w-4 place-items-center rounded-md text-accent transition-colors hover:bg-rust hover:text-white"
              aria-label={`Revoke ${p.role}`}
            >
              ×
            </button>
          </span>
        ))}
      </div>

      <div className="mt-3 flex items-center gap-2">
        <select
          value={selectedRole}
          onChange={(e) => setSelectedRole(e.target.value)}
          className="select cursor-pointer rounded-lg border border-line bg-surface px-2 py-1.5 text-xs text-ink outline-none focus:border-accent"
        >
          {GRANTABLE_ROLES.map((r) => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
        <button onClick={handleGrant} className="btn btn-ghost btn-sm">
          <PlusIcon size={12} />
          Grant access
        </button>
      </div>
    </div>
  );
}
