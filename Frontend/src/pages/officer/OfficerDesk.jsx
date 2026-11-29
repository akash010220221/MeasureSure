import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Inbox, ClipboardList, CalendarClock, Archive, Loader2, AlertCircle } from "lucide-react";
import api, { parseApiError } from "../../api";
import { useAuth } from "../../context/AuthContext";
import StatusBadge from "../../components/StatusBadge";

const TABS = [
  { key: "new",       label: "New",                  statuses: ["submitted"],            icon: Inbox },
  { key: "review",    label: "Under Review",         statuses: ["under_review"],         icon: ClipboardList },
  { key: "inspect",   label: "Inspection Scheduled", statuses: ["inspection_scheduled"], icon: CalendarClock },
  { key: "closed",    label: "Closed",               statuses: ["approved", "rejected", "withdrawn"], icon: Archive },
];

export default function OfficerDesk() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("new");
  // "all" | "me" | "unassigned" | "<officer id>"
  const [owner, setOwner] = useState(user.role === "officer" ? "me" : "all");
  const [officers, setOfficers] = useState([]);

  useEffect(() => {
    api
      .get("verification-requests/")
      .then(({ data }) => setRequests(data))
      .catch((err) => setError(parseApiError(err).message))
      .finally(() => setLoading(false));
    // Officer list only feeds the filter; the desk still works without it
    api.get("auth/officers/").then(({ data }) => setOfficers(data)).catch(() => {});
  }, []);

  const scoped = useMemo(() => {
    if (owner === "all") return requests;
    if (owner === "unassigned") return requests.filter((r) => !r.assigned_officer);
    const officerId = owner === "me" ? user.id : Number(owner);
    return requests.filter((r) => r.assigned_officer === officerId);
  }, [requests, owner, user.id]);
  const counts = Object.fromEntries(
    TABS.map((t) => [t.key, scoped.filter((r) => t.statuses.includes(r.status)).length])
  );
  const active = TABS.find((t) => t.key === tab);
  // Oldest first for open queues (first come, first served); newest first for closed
  const rows = scoped
    .filter((r) => active.statuses.includes(r.status))
    .sort((a, b) => (tab === "closed" ? -1 : 1) * (new Date(a.created_at) - new Date(b.created_at)));

  return (
    <div className="bg-gray-50 px-4 py-10">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-bold text-[#1a3a6b]">Officer Desk</h2>
            <p className="text-sm text-gray-500">
              Review applications, schedule inspections and record decisions.
            </p>
          </div>
          <div className="flex items-center gap-2 text-sm text-gray-700">
            <label htmlFor="owner-filter">Show:</label>
            <select id="owner-filter" value={owner} onChange={(e) => setOwner(e.target.value)}
              className="rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm
                         focus:border-[#1a3a6b] focus:outline-none focus:ring-2 focus:ring-[#1a3a6b]/20">
              <option value="all">All requests</option>
              {user.role === "officer" && <option value="me">Assigned to me</option>}
              <option value="unassigned">Unassigned</option>
              {officers.length > 0 && (
                <optgroup label="By officer">
                  {officers
                    .filter((o) => o.id !== user.id)
                    .map((o) => (
                      <option key={o.id} value={o.id}>{o.name} · {o.open_requests} open</option>
                    ))}
                </optgroup>
              )}
            </select>
          </div>
        </div>

        {/* Tabs */}
        <div role="tablist" className="flex flex-wrap gap-2">
          {TABS.map(({ key, label, icon: Icon }) => (
            <button key={key} role="tab" aria-selected={tab === key} onClick={() => setTab(key)}
              className={`inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm font-medium
                ${tab === key
                  ? "border-[#1a3a6b] bg-[#1a3a6b] text-white"
                  : "border-gray-200 bg-white text-gray-700 hover:bg-gray-100"}`}>
              <Icon size={16} aria-hidden="true" />
              {label}
              <span className={`rounded-full px-2 text-xs tabular-nums
                ${tab === key ? "bg-white/20" : "bg-gray-100 text-gray-600"}`}>
                {counts[key]}
              </span>
            </button>
          ))}
        </div>

        <section className="rounded-2xl border border-gray-100 bg-white p-6 shadow">
          {loading ? (
            <div className="flex items-center gap-2 text-gray-400">
              <Loader2 size={18} className="animate-spin" /> Loading…
            </div>
          ) : error ? (
            <div role="alert" className="flex items-start gap-2 text-sm text-red-700">
              <AlertCircle size={18} className="mt-0.5 shrink-0" /> {error}
            </div>
          ) : rows.length === 0 ? (
            <p className="py-6 text-center text-sm text-gray-400">Nothing in this queue.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[720px] text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-gray-400">
                    <th className="pb-2 pr-4">Ref</th>
                    <th className="pb-2 pr-4">Instrument</th>
                    <th className="pb-2 pr-4">Applicant</th>
                    <th className="pb-2 pr-4">Assigned To</th>
                    <th className="pb-2 pr-4">Status</th>
                    <th className="pb-2">Submitted</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.id} tabIndex={0}
                      onClick={() => navigate(`/officer/requests/${r.id}`)}
                      onKeyDown={(e) => e.key === "Enter" && navigate(`/officer/requests/${r.id}`)}
                      className="cursor-pointer border-b last:border-0 hover:bg-gray-50 focus:bg-gray-50 focus:outline-none">
                      <td className="py-3 pr-4 font-medium text-[#1a3a6b]">{r.reference}</td>
                      <td className="py-3 pr-4">
                        <p className="text-gray-800">{r.instrument_detail?.name}</p>
                        <p className="font-mono text-xs text-gray-500">{r.instrument_detail?.serial_number}</p>
                      </td>
                      <td className="py-3 pr-4">
                        <p className="text-gray-800">{r.applicant_name}</p>
                        <p className="text-xs text-gray-500">{r.applicant_email}</p>
                      </td>
                      <td className="py-3 pr-4 text-gray-600">
                        {r.assigned_officer === user.id
                          ? "You"
                          : r.assigned_officer_name || (
                            <span className="rounded bg-amber-50 px-2 py-0.5 text-xs font-medium text-amber-800">
                              Unassigned
                            </span>
                          )}
                      </td>
                      <td className="py-3 pr-4">
                        <StatusBadge status={r.status} />
                        {r.fee_status === "submitted" && (
                          <p className="mt-1 text-xs font-medium text-blue-700">Payment to confirm</p>
                        )}
                        {r.fee_status === "unpaid" && r.status !== "withdrawn" && r.status !== "rejected" && (
                          <p className="mt-1 text-xs text-amber-700">Fee unpaid</p>
                        )}
                      </td>
                      <td className="py-3 text-gray-500">{new Date(r.created_at).toLocaleDateString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
