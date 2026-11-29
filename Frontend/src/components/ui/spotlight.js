/**
 * One document-level listener feeds the pointer position to any `.spotlight`
 * element (see index.css), so components need no extra code or state.
 * Skipped on touch-only devices and when the user prefers reduced motion.
 */
export function installSpotlight() {
  if (typeof window === "undefined" || !window.matchMedia) return;
  if (!window.matchMedia("(hover: hover)").matches) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  document.addEventListener("pointermove", (e) => {
    const el = e.target instanceof Element ? e.target.closest(".spotlight") : null;
    if (!el) return;
    const r = el.getBoundingClientRect();
    el.style.setProperty("--mx", `${e.clientX - r.left}px`);
    el.style.setProperty("--my", `${e.clientY - r.top}px`);
  }, { passive: true });
}
