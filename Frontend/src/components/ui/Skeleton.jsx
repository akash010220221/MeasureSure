/** Loading placeholders that match the layout they stand in for. */

export function SkeletonText({ className = "h-4 w-full" }) {
  return <div className={`skeleton ${className}`} />;
}

export function SkeletonTiles({ count = 4 }) {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-hidden="true">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="card p-5">
          <div className="flex items-center gap-4">
            <div className="skeleton h-11 w-11 rounded-full" />
            <div className="flex-1 space-y-2">
              <div className="skeleton h-6 w-12" />
              <div className="skeleton h-3 w-28" />
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

export function SkeletonRows({ rows = 5, cols = 5 }) {
  return (
    <div className="space-y-3" aria-hidden="true">
      {Array.from({ length: rows }).map((_, r) => (
        <div key={r} className="flex items-center gap-4">
          {Array.from({ length: cols }).map((__, c) => (
            <div key={c} className={`skeleton h-4 ${c === 0 ? "w-16" : c === 1 ? "flex-[2]" : "flex-1"}`} />
          ))}
        </div>
      ))}
    </div>
  );
}

/** Screen-reader friendly wrapper: announces loading, shows the skeleton visually. */
export default function Loading({ label, children }) {
  return (
    <div role="status" aria-live="polite">
      <span className="sr-only">{label}</span>
      {children}
    </div>
  );
}
