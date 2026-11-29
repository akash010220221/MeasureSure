import { ChevronLeft, ChevronRight } from "lucide-react";
import { useT } from "../i18n";

/** Previous / next pager for paged API lists ({ count, page, total_pages }). */
export default function Pager({ page, totalPages, count, onPage, label = "items" }) {
  const { t } = useT();
  if (!totalPages || totalPages <= 1) {
    return count ? <p className="mt-4 text-xs text-slate-500">{count} {label}</p> : null;
  }
  const btn =
    "inline-flex items-center gap-1 rounded-lg border border-gray-200 bg-white px-3 py-1.5 text-sm " +
    "text-slate-700 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-40";
  return (
    <nav aria-label={t("Pagination")} className="mt-4 flex flex-wrap items-center justify-between gap-3">
      <p className="text-xs text-slate-500">{t("Page")}{" "}<span className="tabular-nums">{page}</span>{" "}{t("of")}{" "}<span className="tabular-nums">{totalPages}</span>
        {" · "}{count} {label}
      </p>
      <div className="flex gap-2">
        <button className={btn} disabled={page <= 1} onClick={() => onPage(page - 1)}>
          <ChevronLeft size={15} />{" "}{t("Previous")}</button>
        <button className={btn} disabled={page >= totalPages} onClick={() => onPage(page + 1)}>{t("Next")}{" "}<ChevronRight size={15} />
        </button>
      </div>
    </nav>
  );
}
