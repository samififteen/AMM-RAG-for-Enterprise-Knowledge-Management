"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { LogoMark, SignOutIcon, ShieldIcon, ChatIcon, FilesIcon, BarsIcon } from "@/components/icons";

const LINKS = [
  { href: "/chat", label: "Chat", icon: ChatIcon },
  { href: "/documents", label: "Documents", icon: FilesIcon },
];

function initials(name: string | undefined, email: string | undefined) {
  const source = (name || email || "?").trim();
  const parts = source.split(/[\s@._-]+/).filter(Boolean);
  return ((parts[0]?.[0] ?? "") + (parts[1]?.[0] ?? "")).toUpperCase() || "?";
}

export function TopNav({ onMenu }: { onMenu?: () => void }) {
  const pathname = usePathname();
  const { user, logout } = useAuth();
  const isAdmin = user?.role.name === "ADMIN";
  const links = isAdmin ? [...LINKS, { href: "/admin", label: "Admin", icon: ShieldIcon }] : LINKS;

  return (
    <header className="sticky top-0 z-40 border-b border-rail-line bg-rail/95 text-rail-text shadow-rail backdrop-blur-md">
      <div className="flex items-center justify-between gap-2 px-3 py-2.5 sm:px-6">
        <div className="flex min-w-0 items-center gap-3 sm:gap-7">
          {onMenu && (
            <button
              type="button"
              onClick={onMenu}
              aria-label="Toggle conversations"
              className="grid h-9 w-9 shrink-0 place-items-center rounded-xl border border-rail-line text-rail-soft transition-all hover:bg-white/[0.06] hover:text-rail-text md:hidden"
            >
              <BarsIcon size={17} />
            </button>
          )}
          <Link href="/chat" className="flex shrink-0 items-center gap-2.5 transition-opacity hover:opacity-85">
            <LogoMark size={26} />
            <span className="hidden text-[15px] font-semibold tracking-tight min-[420px]:inline">
              AMM<span className="text-mint">·</span>RAG
            </span>
          </Link>

          <nav className="flex items-center gap-1 rounded-xl bg-white/[0.04] p-1 sm:gap-1">
            {links.map((link) => {
              const active = pathname?.startsWith(link.href);
              const Icon = link.icon;
              return (
                <Link
                  key={link.href}
                  href={link.href}
                  aria-label={link.label}
                  className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[13px] font-medium transition-all sm:px-3 ${
                    active
                      ? "bg-gradient-to-b from-white/[0.14] to-white/[0.06] text-white shadow-[0_1px_0_rgba(255,255,255,0.08)_inset]"
                      : "text-rail-soft hover:text-rail-text"
                  }`}
                >
                  <Icon size={14} className={active ? "text-mint" : ""} />
                  {/* Labels drop to icon-only on very narrow screens so three
                      pills (Chat/Documents/Admin) never collide with the
                      user chip; aria-label keeps the link named. */}
                  <span className="hidden min-[520px]:inline">{link.label}</span>
                </Link>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {user && (
            <div className="flex items-center gap-2.5 rounded-xl border border-rail-line bg-white/[0.04] py-1 pl-1 pr-3">
              <span className="grid h-7 w-7 place-items-center rounded-lg bg-gradient-to-br from-accent to-mint text-[11px] font-bold text-white">
                {initials(user.full_name, user.email)}
              </span>
              <span className="hidden leading-tight sm:block">
                <span className="block text-[13px] font-medium text-rail-text">{user.full_name}</span>
                <span className="block text-[10.5px] font-medium uppercase tracking-wider text-mint/90">
                  {user.role.name}
                </span>
              </span>
            </div>
          )}
          <button
            onClick={logout}
            title="Sign out"
            className="flex items-center gap-1.5 rounded-xl border border-rail-line px-3 py-2 text-[13px] font-medium text-rail-soft transition-all hover:border-white/20 hover:bg-white/[0.06] hover:text-rail-text"
          >
            <SignOutIcon size={14} />
            <span className="hidden sm:inline">Sign out</span>
          </button>
        </div>
      </div>
    </header>
  );
}
