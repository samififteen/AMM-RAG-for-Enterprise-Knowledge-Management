"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";

export default function Home() {
  const { token, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (isLoading) return;
    router.replace(token ? "/chat" : "/login");
  }, [isLoading, token, router]);

  return (
    <main className="flex min-h-screen flex-col items-center justify-center gap-4">
      <span className="spinner" />
      <p className="text-sm text-ink-soft">Loading your workspace…</p>
    </main>
  );
}
