import type { PointerEvent as ReactPointerEvent } from "react";

/**
 * Pointer-following spotlight for cards — the reactbits "SpotlightCard"
 * pattern, reimplemented with zero dependencies.
 *
 * The `.spotlight-card` class in globals.css paints a radial mint glow that
 * tracks the cursor; this helper just publishes the pointer position as the
 * `--mx` / `--my` custom properties that gradient reads.
 *
 * Usage:  <div className="card spotlight-card" {...spotlight()}> … </div>
 */
export function spotlight() {
  return {
    onPointerMove(event: ReactPointerEvent<HTMLElement>) {
      const el = event.currentTarget;
      const rect = el.getBoundingClientRect();
      el.style.setProperty("--mx", `${event.clientX - rect.left}px`);
      el.style.setProperty("--my", `${event.clientY - rect.top}px`);
    },
  };
}
