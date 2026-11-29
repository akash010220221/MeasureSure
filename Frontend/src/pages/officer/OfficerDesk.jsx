import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Inbox, ClipboardList, CalendarClock, Archive, AlertCircle, Search } from "lucide-react";
import api, { parseApiError } from "../../api";
import { useAuth } from "../../context/AuthContext";
import StatusBadge from "../../components/StatusBadge";
import Pager from "../../components/Pager";
import Loading, { SkeletonRows } from "../../components/ui/Skeleton";

const PAGE_SIZE = 20;

const TABS = [
  { key: "new",       label: "New",                  statuses: ["submitted"],            icon: Inbox },
  { key: "review",    label: "Under Review",         statuses: ["under_review"],         icon: ClipboardList },
  { key: "inspect",   label: "Inspection Scheduled", statuses: ["inspection_scheduled"], icon: CalendarClock },
  { key: "closed",    label: "Closed",               statuses: ["approved", "rejected", "withdrawn"], icon: Archive },
];

export default function OfficerDesk() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [tab, setTab] = useState("new");
  // "all" | "me" | "unassigned" | "<officer id>"
  const [owner, setOwner] = useState(user.role === "officer" ? "me" : "all");
  const [officers, setOfficers] = useState([]);
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");   // debounced query sent to the API
  const [page, setPage] = useState(1);
  const [list, setList] = useState({ key: null, data: null, error: "" });
  const [counts, setCounts] = useState({});

  // Officer list only feeds the filter; the desk still works without it
  useEffect(() => {
    api.get("auth/officers/").then(({ data }) => setOfficers(data)).catch(() => {});
  }, []);

  // Wait until typing pauses before searching
  useEffect(() => {
    const t = setTimeout(() => { setSearch(query.trim()); setPage(1); }, 350);
    return () => clearTimeout(t);
  }, [query]);

  const active = TABS.find((t) => t.key === tab);
  const filters = { ...(owner !== "all" && { assigned: owner }), ...(search && { search }) };
  const key = JSON.stringify([tab, owner, search, page]);

  // One page of the active tab (server-side). Open queues oldest first; closed newest first.
  useEffect(() => {
    let cancelled = false;
    api.get("verification-requests/", { params: {
      ...filters, status: active.statuses.join(","), page, page_size: PAGE_SIZE,
      ...(tab !== "closed" && { ordering: "oldest" }),
    } })
      .then(({ data }) => !cancelled && setList({ key, data, error: "" }))
      .catch((err) => !cancelled && setList({ key, data: null, error: parseApiError(err).message }));
    api.get("verification-requests/counts/", { params: filters })
      .then(({ data }) => !cancelled && setCounts(data.by_status))
      .catch(() => {});
    return () => { cancelled = true; };
    // filters/active are derived from these values
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  const loading = list.key !== key;
  const error = list.error;
  const rows = list.data?.results || [];
  const tabCount = (t) => t.statuses.reduce((n, st) => n + (counts[st] || 0), 0);
  const chooseTab = (k) => { setTab(k); setPage(1); };

  return (
    <div className="bg-canvas px-4 py-10">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="page-title">Officer Desk</h2>
            <p className="text-sm text-slate-500">
              Review applications, schedule inspections and record decisions.
            </p>
          </div>
          <div className="flex items-center gap-2 text-sm text-slate-700">
            <label htmlFor="owner-filter">Show:</label>
            <select id="owner-filter" value={owner} onChange={(e) => { setOwner(e.target.value); setPage(1); }}
              className="rounded-lg border border-line bg-white px-3 py-2 text-sm
                         focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15">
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

        <div className="relative max-w-md">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" aria-hidden="true" />
          <input value={query} onChange={(e) => setQuery(e.target.value)} aria-label="Search requests"
            placeholder="Search VR-12, serial no., applicant name or email"
            className="w-full rounded-lg border border-line bg-white py-2 pl-9 pr-3 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15" />
        </div>

        {/* Tabs */}
        <div role="tablist" className="flex flex-wrap gap-2">
          {TABS.map(({ key, label, icon: Icon }) => (
            <button key={key} role="tab" aria-selected={tab === key} onClick={() => chooseTab(key)}
              className={`inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm font-medium
                ${tab === key
                  ? "border-line bg-primary text-white"
                  : "border-line bg-white text-slate-700 hover:bg-slate-100"}`}>
              <Icon size={16} aria-hidden="true" />
              {label}
              <span className={`rounded-full px-2 text-xs tabular-nums
                ${tab === key ? "bg-white/20" : "bg-slate-100 text-slate-600"}`}>
                {tabCount(TABS.find((t) => t.key === key))}
              </span>
            </button>
          ))}
        </div>

        <section className="rounded-xl border border-line bg-white p-6 shadow-card">
          {loading && !list.data ? (
            <Loading label="Loading…"><SkeletonRows rows={6} cols={6} /></Loading>
          ) : error ? (
            <div role="alert" className="flex items-start gap-2 text-sm text-red-700">
              <AlertCircle size={18} className="mt-0.5 shrink-0" /> {error}
            </div>
          ) : rows.length === 0 ? (
            <p className="py-6 text-center text-sm text-slate-400">
              {search ? "No requests match your search." : "Nothing in this queue."}
            </p>
          ) : (
            <div className={`overflow-x-auto ${loading ? "opacity-60" : ""}`}>
              <table className="w-full min-w-[720px] text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-400">
                    <th className="pb-2 pr-4">Ref</th>
                    <th className="pb-2 pr-4">Instrument</th>
                    <th className="pb-2 pr-4">Applicant</th>
                    <th className="pb-2 pr-4">Assigned To</th>
                    <th className="pb-2 pr-4">Status</th>
                    <th className="pb-2">Submitted</th>
                  </tr>
                </thead>
                <tbody className="stagger">
                  {rows.map((r) => (
                    <tr key={r.id} tabIndex={0}
                      onClick={() => navigate(`/officer/requests/${r.id}`)}
                      onKeyDown={(e) => e.key === "Enter" && navigate(`/officer/requests/${r.id}`)}
                      className="cursor-pointer border-b last:border-0 hover:bg-slate-50 focus:bg-slate-50 focus:outline-none">
                      <td className="py-3 pr-4 font-medium text-ink">{r.reference}</td>
                      <td className="py-3 pr-4">
                        <p className="text-slate-800">{r.instrument_detail?.name}</p>
                        <p className="font-mono text-xs text-slate-500">{r.instrument_detail?.serial_number}</p>
                      </td>
                      <td className="py-3 pr-4">
                        <p className="text-slate-800">{r.applicant_name}</p>
                        <p className="text-xs text-slate-500">{r.applicant_email}</p>
                      </td>
                      <td className="py-3 pr-4 text-slate-600">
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
                      <td className="py-3 text-slate-500">{new Date(r.created_at).toLocaleDateString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <Pager page={list.data.page} totalPages={list.data.total_pages} count={list.data.count}
                onPage={setPage} label="requests" />
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
