import StatusBadge from "./StatusBadge";

/** Audit trail of a request, oldest first. `history` comes from the detail API. */
export default function StatusTimeline({ history = [] }) {
  if (!history.length) {
    return <p className="text-sm text-gray-400">No history recorded.</p>;
  }
  return (
    <ol className="relative space-y-5 border-l-2 border-gray-200 pl-6">
      {history.map((h) => (
        <li key={h.id} className="relative">
          <span className="absolute -left-[31px] top-1 h-3.5 w-3.5 rounded-full border-2
                           border-white bg-[#1a3a6b] ring-2 ring-gray-200" aria-hidden="true" />
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge status={h.to_status} />
            <span className="text-xs text-gray-500">
              {new Date(h.created_at).toLocaleString()}
            </span>
          </div>
          <p className="mt-1 text-sm text-gray-600">
            by <span className="font-medium text-gray-800">{h.changed_by_name}</span>
            {h.changed_by_role !== "applicant" && (
              <span className="text-gray-400"> ({h.changed_by_role})</span>
            )}
          </p>
          {h.remarks && (
            <p className="mt-1 rounded-lg bg-gray-50 px-3 py-2 text-sm text-gray-700">{h.remarks}</p>
          )}
        </li>
      ))}
    </ol>
  );
}
