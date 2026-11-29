import { UserCheck } from "lucide-react";
import StatusBadge from "./StatusBadge";
import { useT } from "../i18n";

/**
 * Audit trail of a request, oldest first: status changes plus officer
 * assignments, merged by time. Both arrays come from the detail API.
 */
export default function StatusTimeline({ history = [], assignments = [] }) {
  const { t } = useT();
  const events = [
    ...history.map((h) => ({ ...h, kind: "status" })),
    ...assignments.map((a) => ({ ...a, kind: "assignment" })),
  ].sort((a, b) => new Date(a.created_at) - new Date(b.created_at));

  if (!events.length) {
    return <p className="text-sm text-gray-400">{t("No history recorded.")}</p>;
  }

  return (
    <ol className="relative space-y-5 border-l-2 border-gray-200 pl-6">
      {events.map((ev) => (
        <li key={`${ev.kind}-${ev.id}`} className="relative">
          <span className={`absolute -left-[31px] top-1 h-3.5 w-3.5 rounded-full border-2 border-white
                           ring-2 ring-gray-200 ${ev.kind === "status" ? "bg-[#1a3a6b]" : "bg-[#f4a700]"}`}
                aria-hidden="true" />
          {ev.kind === "status" ? <StatusEvent ev={ev} /> : <AssignmentEvent ev={ev} />}
        </li>
      ))}
    </ol>
  );
}

function When({ at }) {
  return <span className="text-xs text-gray-500">{new Date(at).toLocaleString()}</span>;
}

function By({ name, role }) {
  return (
    <>
      <span className="font-medium text-gray-800">{name}</span>
      {role !== "applicant" && <span className="text-gray-400"> ({role})</span>}
    </>
  );
}

function StatusEvent({ ev }) {
  const { t } = useT();
  return (
    <>
      <div className="flex flex-wrap items-center gap-2">
        <StatusBadge status={ev.to_status} />
        <When at={ev.created_at} />
      </div>
      <p className="mt-1 text-sm text-gray-600">{t("by")}{" "}<By name={ev.changed_by_name} role={ev.changed_by_role} />
      </p>
      {ev.remarks && (
        <p className="mt-1 rounded-lg bg-gray-50 px-3 py-2 text-sm text-gray-700">{ev.remarks}</p>
      )}
    </>
  );
}

function AssignmentEvent({ ev }) {
  const { t } = useT();
  const selfClaim = ev.to_officer_name && ev.changed_by_name === ev.to_officer_name && !ev.from_officer;
  let text;
  if (!ev.to_officer) text = <>{t("Unassigned from")}{" "}<b className="font-medium">{ev.from_officer_name}</b></>;
  else if (selfClaim) text = <>{t("Taken up by")}{" "}<b className="font-medium">{ev.to_officer_name}</b></>;
  else if (ev.from_officer) text = <>{t("Reassigned from")}{" "}<b className="font-medium">{ev.from_officer_name}</b>{" "}{t("to")}{" "}<b className="font-medium">{ev.to_officer_name}</b></>;
  else text = <>{t("Assigned to")}{" "}<b className="font-medium">{ev.to_officer_name}</b></>;

  return (
    <>
      <div className="flex flex-wrap items-center gap-2">
        <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs
                         font-semibold text-amber-800">
          <UserCheck size={13} aria-hidden="true" />{" "}{t("ASSIGNMENT")}</span>
        <When at={ev.created_at} />
      </div>
      <p className="mt-1 text-sm text-gray-700">{text}</p>
      {!selfClaim && (
        <p className="text-sm text-gray-600">{t("by")}{" "}<By name={ev.changed_by_name} role={ev.changed_by_role} />
        </p>
      )}
    </>
  );
}
