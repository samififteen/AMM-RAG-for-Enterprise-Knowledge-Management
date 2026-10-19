"use client";

import { useEffect, useRef, useState } from "react";

/**
 * Animated number counter for stat tiles (reactbits "CountUp" / 21st.dev
 * stat-card pattern), built on requestAnimationFrame so the admin dashboard
 * gains no animation dependency. Re-animates from the previous value when the
 * target changes, and snaps instantly when the user prefers reduced motion.
 */
export function CountUp({
  value,
  duration = 900,
  decimals = 0,
}: {
  value: number;
  duration?: number;
  decimals?: number;
}) {
  const [display, setDisplay] = useState(0);
  const previous = useRef(0);

  useEffect(() => {
    const from = previous.current;
    const delta = value - from;
    if (delta === 0) return;

    // Reduced motion snaps to the target on the first frame instead of
    // tweening — scheduled through rAF so the effect body itself never
    // writes state synchronously.
    const reduced =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const span = reduced ? 0 : duration;

    let frame = 0;
    const started = performance.now();

    const tick = (now: number) => {
      const t = span === 0 ? 1 : Math.min(1, (now - started) / span);
      const eased = 1 - Math.pow(1 - t, 3); // easeOutCubic
      setDisplay(from + delta * eased);
      if (t < 1) {
        frame = requestAnimationFrame(tick);
      } else {
        previous.current = value;
      }
    };

    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value, duration]);

  return (
    <>
      {display.toLocaleString(undefined, {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      })}
    </>
  );
}
