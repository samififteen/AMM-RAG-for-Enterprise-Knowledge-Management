"use client";

import type { CSSProperties, ReactNode } from "react";

/**
 * Infinite horizontal marquee (the reactbits "Marquee"/"LogoLoop" pattern),
 * CSS-only: the track holds two identical copies and translates by -50%, so
 * the loop is seamless at any content width. Hover pauses it, and the global
 * reduced-motion rule freezes it for users who ask for less motion.
 */
export function Marquee({
  children,
  duration = 34,
  className = "",
}: {
  children: ReactNode;
  duration?: number;
  className?: string;
}) {
  return (
    <div
      className={`marquee relative overflow-hidden ${className}`}
      style={{ "--marquee-duration": `${duration}s` } as CSSProperties}
    >
      <div className="marquee-track">
        <div className="flex shrink-0 items-center gap-3 pr-3">{children}</div>
        <div className="flex shrink-0 items-center gap-3 pr-3" aria-hidden="true">
          {children}
        </div>
      </div>
    </div>
  );
}
