import { STATUS_COLORS, formatStatus } from "../constants/status";

// Status is always shown as text; colour is only a secondary cue
export default function StatusBadge({ status }) {
  return (
    <span className={`inline-block whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-semibold ${STATUS_COLORS[status] || "bg-gray-100 text-gray-700"}`}>
      {formatStatus(status)}
    </span>
  );
}
