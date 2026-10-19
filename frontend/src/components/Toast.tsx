"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { AlertIcon, CheckIcon, InfoIcon } from "@/components/icons";

/**
 * Minimal toast system (shadcn/toast + 21st.dev notification pattern) with no
 * dependencies: a provider that owns the list, a hook for firing toasts, and a
 * fixed viewport with an aria-live region so screen readers hear feedback.
 *
 * Actions in this app are silent today — deleting a document, copying an
 * answer, revoking access — so this exists to make those confirmable.
 */

type Tone = "success" | "error" | "info";

interface ToastItem {
  id: number;
  tone: Tone;
  text: string;
}

type ToastFn = (text: string, tone?: Tone) => void;

const ToastContext = createContext<ToastFn | null>(null);

export function useToast(): ToastFn {
  const fire = useContext(ToastContext);
  if (!fire) throw new Error("useToast() must be used inside <ToastProvider>");
  return fire;
}

const TONES: Record<Tone, { box: string; icon: ReactNode }> = {
  success: {
    box: "border-accent/30 bg-accent-soft text-accent",
    icon: <CheckIcon size={14} />,
  },
  error: {
    box: "border-rust/30 bg-rust-soft text-rust",
    icon: <AlertIcon size={14} />,
  },
  info: {
    box: "border-line bg-surface text-ink-soft",
    icon: <InfoIcon size={14} />,
  },
};

const LIFETIME_MS = 3600;

export function ToastProvider({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const nextId = useRef(0);
  const timers = useRef<number[]>([]);

  useEffect(() => {
    const pending = timers.current;
    return () => pending.forEach((t) => window.clearTimeout(t));
  }, []);

  const fire = useCallback<ToastFn>((text, tone = "info") => {
    const id = ++nextId.current;
    // Keep at most three on screen; drop the oldest when a fourth arrives.
    setToasts((prev) => [...prev.slice(-2), { id, tone, text }]);
    const timer = window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, LIFETIME_MS);
    timers.current.push(timer);
  }, []);

  const value = useMemo(() => fire, [fire]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div
        className="pointer-events-none fixed inset-x-0 bottom-5 z-50 flex flex-col items-center gap-2 px-4 sm:items-end sm:px-6"
        role="status"
        aria-live="polite"
      >
        {toasts.map((t) => {
          const tone = TONES[t.tone];
          return (
            <div
              key={t.id}
              className={`toast-in pointer-events-auto flex max-w-sm items-center gap-2.5 rounded-xl border px-3.5 py-2.5 text-sm font-medium shadow-pop backdrop-blur-sm ${tone.box}`}
            >
              <span className="shrink-0">{tone.icon}</span>
              <span className="leading-snug">{t.text}</span>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}
