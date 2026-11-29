import { useEffect, useState } from "react";
import { Search, Loader2, AlertCircle, CheckCircle2, Save, Users } from "lucide-react";
import api, { parseApiError } from "../../api";
import { useAuth } from "../../context/AuthContext";
import Pager from "../../components/Pager";

const ROLES = [
  { value: "applicant", label: "Applicant" },
  { value: "officer",   label: "Verification Officer" },
  { value: "admin",     label: "Administrator" },
];

const ROLE_FILTERS = [{ value: "all", label: "All" }, ...ROLES];

const ROLE_BADGE = {
  applicant: "bg-gray-100 text-gray-700",
  officer:   "bg-blue-100 text-blue-800",
  admin:     "bg-[#1a3a6b] text-white",
};

function UserRow({ u, isSelf, onSaved }) {
  const [role, setRole] = useState(u.role);
  const [active, setActive] = useState(u.is_active);
  const [verified, setVerified] = useState(u.email_verified);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null); // { ok: bool, text }

  const dirty = role !== u.role || active !== u.is_active || verified !== u.email_verified;

  const save = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const { data } = await api.patch(`auth/users/${u.id}/`, {
        role, is_active: active, email_verified: verified,
      });
      onSaved(data);
      setMsg({ ok: true, text: "Saved" });
    } catch (err) {
      setMsg({ ok: false, text: parseApiError(err).message });
      setRole(u.role);
      setActive(u.is_active);
      setVerified(u.email_verified);
    } finally {
      setBusy(false);
    }
  };

  const name = [u.first_name, u.last_name].filter(Boolean).join(" ") || u.username;

  return (
    <tr className="border-b align-top last:border-0">
      <td className="py-3 pr-4">
        <p className="font-medium text-gray-800">
          {name} {isSelf && <span className="text-xs font-normal text-gray-500">(you)</span>}
        </p>
        <p className="text-xs text-gray-500">{u.email}</p>
        {u.organization && <p className="text-xs text-gray-400">{u.organization}</p>}
      </td>
      <td className="py-3 pr-4">
        <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold ${ROLE_BADGE[u.role]}`}>
          {u.role_display}
        </span>
        {u.role === "officer" && (
          <p className="mt-1 text-xs text-gray-500">{u.open_assigned} open request(s)</p>
        )}
      </td>
      <td className="py-3 pr-4">
        <label className="sr-only" htmlFor={`role-${u.id}`}>Role for {u.email}</label>
        <select id={`role-${u.id}`} value={role} disabled={isSelf || busy}
          onChange={(e) => { setRole(e.target.value); setMsg(null); }}
          className="rounded-lg border border-gray-300 bg-white px-2 py-1.5 text-sm
                     focus:border-[#1a3a6b] focus:outline-none focus:ring-2 focus:ring-[#1a3a6b]/20
                     disabled:cursor-not-allowed disabled:bg-gray-100">
          {ROLES.map((r) => <option key={r.value} value={r.value}>{r.label}</option>)}
        </select>
      </td>
      <td className="py-3 pr-4">
        <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-gray-700">
          <input type="checkbox" className="rounded" checked={active} disabled={isSelf || busy}
            onChange={(e) => { setActive(e.target.checked); setMsg(null); }} />
          {active ? "Active" : "Inactive"}
        </label>
        <label className="mt-1 flex cursor-pointer items-center gap-2 text-xs text-gray-600"
          title="Unverified users can't sign in. Tick to verify on their behalf.">
          <input type="checkbox" className="rounded" checked={verified} disabled={isSelf || busy}
            onChange={(e) => { setVerified(e.target.checked); setMsg(null); }} />
          {verified ? "Email verified" : <span className="font-medium text-amber-700">Email not verified</span>}
        </label>
      </td>
      <td className="py-3 pr-4 text-xs text-gray-500">
        {new Date(u.date_joined).toLocaleDateString()}
      </td>
      <td className="py-3 text-right">
        {isSelf ? (
          <span className="text-xs text-gray-400">Can't edit yourself</span>
        ) : (
          <button onClick={save} disabled={!dirty || busy}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#1a3a6b] px-3 py-1.5 text-xs
                       font-semibold text-white hover:bg-[#152f58] disabled:opacity-30">
            {busy ? <Loader2 size={14} className="animate-spin" /> : <Save size={14} />} Save
          </button>
        )}
        {msg && (
          <p role={msg.ok ? "status" : "alert"}
            className={`mt-1 flex items-start justify-end gap-1 text-xs ${msg.ok ? "text-green-700" : "text-red-600"}`}>
            {msg.ok ? <CheckCircle2 size={13} className="mt-px shrink-0" /> : <AlertCircle size={13} className="mt-px shrink-0" />}
            <span className="max-w-[16rem] text-right">{msg.text}</span>
          </p>
        )}
      </td>
    </tr>
  );
}

export default function ManageUsers() {
  const { user } = useAuth();
  const [roleFilter, setRoleFilter] = useState("all");
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");   // debounced query sent to the API
  const [page, setPage] = useState(1);
  const [list, setList] = useState({ key: null, data: null, error: "" });
  const [counts, setCounts] = useState({});
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    const t = setTimeout(() => { setSearch(query.trim()); setPage(1); }, 350);
    return () => clearTimeout(t);
  }, [query]);

  const key = JSON.stringify([roleFilter, search, page, refresh]);
  useEffect(() => {
    let cancelled = false;
    const params = { page, page_size: 25, ...(search && { search }),
      ...(roleFilter !== "all" && { role: roleFilter }) };
    api.get("auth/users/", { params })
      .then(({ data }) => !cancelled && setList({ key, data, error: "" }))
      .catch((err) => !cancelled && setList({ key, data: null, error: parseApiError(err).message }));
    api.get("auth/users/counts/", { params: search ? { search } : {} })
      .then(({ data }) => !cancelled && setCounts(data))
      .catch(() => {});
    return () => { cancelled = true; };
    // params are derived from the values in key
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  const loading = list.key !== key && !list.data;
  const error = list.error;
  const visible = list.data?.results || [];

  // A saved row may have changed role: refresh the page and the counts
  const replaceUser = () => setRefresh((n) => n + 1);

  return (
    <div className="bg-gray-50 px-4 py-10">
      <div className="mx-auto max-w-6xl space-y-6">
        <div>
          <h2 className="flex items-center gap-2 text-2xl font-bold text-[#1a3a6b]">
            <Users size={24} /> Manage Users
          </h2>
          <p className="text-sm text-gray-500">
            Change a user's role or deactivate their account. Role changes apply to their next
            request; they see the new menus after signing in again.
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div role="tablist" className="flex flex-wrap gap-2">
            {ROLE_FILTERS.map((f) => (
              <button key={f.value} role="tab" aria-selected={roleFilter === f.value}
                onClick={() => { setRoleFilter(f.value); setPage(1); }}
                className={`rounded-lg border px-3 py-1.5 text-sm font-medium
                  ${roleFilter === f.value
                    ? "border-[#1a3a6b] bg-[#1a3a6b] text-white"
                    : "border-gray-200 bg-white text-gray-700 hover:bg-gray-100"}`}>
                {f.label} <span className="tabular-nums opacity-70">({counts[f.value] ?? 0})</span>
              </button>
            ))}
          </div>
          <div className="relative">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input value={query} onChange={(e) => setQuery(e.target.value)}
              placeholder="Search name, email, organization" aria-label="Search users"
              className="w-72 max-w-full rounded-lg border border-gray-300 bg-white py-2 pl-9 pr-3 text-sm
                         focus:border-[#1a3a6b] focus:outline-none focus:ring-2 focus:ring-[#1a3a6b]/20" />
          </div>
        </div>

        <section className="rounded-2xl border border-gray-100 bg-white p-6 shadow">
          {loading ? (
            <div className="flex items-center gap-2 text-gray-400">
              <Loader2 size={18} className="animate-spin" /> Loading users…
            </div>
          ) : error ? (
            <p role="alert" className="text-sm text-red-600">{error}</p>
          ) : visible.length === 0 ? (
            <p className="py-6 text-center text-sm text-gray-400">No users match.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px] text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-gray-400">
                    <th className="pb-2 pr-4">User</th>
                    <th className="pb-2 pr-4">Current Role</th>
                    <th className="pb-2 pr-4">Change Role</th>
                    <th className="pb-2 pr-4">Account</th>
                    <th className="pb-2 pr-4">Joined</th>
                    <th className="pb-2" />
                  </tr>
                </thead>
                <tbody>
                  {visible.map((u) => (
                    <UserRow key={u.id} u={u}
                      isSelf={u.id === user.id} onSaved={replaceUser} />
                  ))}
                </tbody>
              </table>
              <Pager page={list.data.page} totalPages={list.data.total_pages} count={list.data.count}
                onPage={setPage} label="users" />
            </div>
          )}
        </section>

        <p className="text-xs text-gray-500">
          An officer who still has open requests can't be moved to another role or deactivated.
          Reassign their requests from the Officer Desk first. Django-admin access (staff status)
          is managed in the admin portal.
        </p>
      </div>
    </div>
  );
}
