import { useEffect, useState } from "react";

const prefersReducedMotion = () =>
  typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

/**
 * Counts a whole number up from 0 (ease-out). Anything that isn't a whole
 * number is rendered as-is. Screen readers get the final value only.
 */
export default function CountUp({ value, duration = 900 }) {
  const n = Number(value);
  const animate = Number.isInteger(n) && n > 0;
  const [shown, setShown] = useState(0);

  useEffect(() => {
    if (!animate) return undefined;
    let raf;
    const start = performance.now();
    const tick = (now) => {
      const p = prefersReducedMotion() ? 1 : Math.min(1, (now - start) / duration);
      setShown(Math.round(n * (1 - (1 - p) ** 3)));
      if (p < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [animate, n, duration]);

  if (!animate) return value;
  return (
    <>
      <span aria-hidden="true">{shown}</span>
      <span className="sr-only">{n}</span>
    </>
  );
}
