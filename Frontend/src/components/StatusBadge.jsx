import { STATUS_COLORS, STATUS_LABELS, formatStatus } from "../constants/status";
import { useT } from "../i18n";

// Status is always shown as text; colour is only a secondary cue
export default function StatusBadge({ status }) {
  const { t } = useT();
  return (
    <span className={`inline-block whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase ${STATUS_COLORS[status] || "bg-slate-100 text-slate-700"}`}>
      {STATUS_LABELS[status] ? t(STATUS_LABELS[status]) : formatStatus(status)}
    </span>
  );
}
