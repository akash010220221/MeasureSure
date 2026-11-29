import { ChevronLeft, ChevronRight } from "lucide-react";

/** Previous / next pager for paged API lists ({ count, page, total_pages }). */
export default function Pager({ page, totalPages, count, onPage, label = "items" }) {
  if (!totalPages || totalPages <= 1) {
    return count ? <p className="mt-4 text-xs text-gray-500">{count} {label}</p> : null;
  }
  const btn =
    "inline-flex items-center gap-1 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-sm " +
    "text-gray-700 hover:bg-gray-100 disabled:cursor-not-allowed disabled:opacity-40";
  return (
    <nav aria-label="Pagination" className="mt-4 flex flex-wrap items-center justify-between gap-3">
      <p className="text-xs text-gray-500">
        Page <span className="tabular-nums">{page}</span> of <span className="tabular-nums">{totalPages}</span>
        {" · "}{count} {label}
      </p>
      <div className="flex gap-2">
        <button className={btn} disabled={page <= 1} onClick={() => onPage(page - 1)}>
          <ChevronLeft size={15} /> Previous
        </button>
        <button className={btn} disabled={page >= totalPages} onClick={() => onPage(page + 1)}>
          Next <ChevronRight size={15} />
        </button>
      </div>
    </nav>
  );
}
