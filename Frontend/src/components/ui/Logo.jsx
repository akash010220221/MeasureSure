import { useId } from "react";
import { Link } from "react-router-dom";

/** The MeasureSure mark: an ink disc with a gold balance scale (same as the favicon). */
export function LogoMark({ size = 36, className = "" }) {
  const gid = `ms-disc-${useId().replace(/[^a-zA-Z0-9_-]/g, "")}`;
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true" className={className}>
      <defs>
        <linearGradient id={gid} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stopColor="#1e293b" />
          <stop offset="1" stopColor="#0f172a" />
        </linearGradient>
      </defs>
      <circle cx="32" cy="32" r="32" fill={`url(#${gid})`} />
      <g transform="translate(11 11) scale(1.75)" fill="none" stroke="#d4a853" strokeWidth="2.2"
         strokeLinecap="round" strokeLinejoin="round">
        <path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z" />
        <path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z" />
        <path d="M7 21h10" />
        <path d="M12 3v18" />
        <path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2" />
      </g>
    </svg>
  );
}

/** Mark + wordmark. `tone="light"` for dark backgrounds. */
export default function Logo({ to = "/", tone = "dark", compact = false, onClick }) {
  const word = tone === "light" ? "text-white" : "text-ink";
  const sub = tone === "light" ? "text-slate-400" : "text-muted";
  return (
    <Link to={to} onClick={onClick} className="group inline-flex items-center gap-2.5 rounded-lg" aria-label="MeasureSure home">
      <LogoMark size={compact ? 30 : 36} className="transition-transform duration-300 group-hover:rotate-[-6deg]" />
      {!compact && (
        <span className="leading-none">
          <span className={`block font-display text-[1.05rem] font-bold tracking-tight ${word}`}>
            Measure<span className="text-accent">Sure</span>
          </span>
          <span className={`mt-0.5 block text-[0.68rem] font-medium uppercase tracking-[0.12em] ${sub}`}>
            Legal Metrology
          </span>
        </span>
      )}
    </Link>
  );
}
