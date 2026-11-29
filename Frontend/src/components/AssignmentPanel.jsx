import { useEffect, useState } from "react";
import { Loader2, AlertCircle, UserCog } from "lucide-react";
import api, { parseApiError } from "../api";

/**
 * Admin control to assign / reassign / unassign the handling officer.
 * Shown only when the API says `vr.can_assign`; the API re-checks everything.
 */
export default function AssignmentPanel({ vr, onDone }) {
  const [officers, setOfficers] = useState(null); // null = loading
  const [loadError, setLoadError] = useState("");
  const [selected, setSelected] = useState(vr.assigned_officer ? String(vr.assigned_officer) : "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("auth/officers/")
      .then(({ data }) => setOfficers(data))
      .catch((err) => setLoadError(parseApiError(err).message));
  }, []);

  const current = vr.assigned_officer ? String(vr.assigned_officer) : "";
  const unchanged = selected === current;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post(`verification-requests/${vr.id}/assign/`, {
        officer: selected ? Number(selected) : null,
      });
      onDone(data);
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setError(fields.officer || message);
    } finally {
      setBusy(false);
    }
  };

  if (loadError) {
    return <p role="alert" className="text-sm text-red-600">{loadError}</p>;
  }
  if (officers === null) {
    return (
      <p className="flex items-center gap-2 text-sm text-gray-400">
        <Loader2 size={16} className="animate-spin" /> Loading officers…
      </p>
    );
  }
  if (officers.length === 0) {
    return (
      <p className="text-sm text-gray-500">
        No active Verification Officers yet. Set a user's role to "Verification Officer"
        in the admin portal first.
      </p>
    );
  }

  return (
    <form onSubmit={submit} className="space-y-3">
      <div className="flex flex-wrap items-end gap-3">
        <div className="min-w-[16rem] flex-1">
          <label htmlFor="assign-officer" className="mb-1 block text-xs font-medium text-gray-600">
            Handling officer
          </label>
          <select id="assign-officer" value={selected} onChange={(e) => setSelected(e.target.value)}
            className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-800
                       focus:border-[#1a3a6b] focus:outline-none focus:ring-2 focus:ring-[#1a3a6b]/20">
            <option value="">— Unassigned —</option>
            {officers.map((o) => (
              <option key={o.id} value={o.id}>
                {o.name} ({o.email}) · {o.open_requests} open
              </option>
            ))}
          </select>
        </div>
        <button type="submit" disabled={busy || unchanged}
          className="inline-flex items-center gap-2 rounded-lg bg-[#1a3a6b] px-5 py-2 text-sm
                     font-semibold text-white hover:bg-[#152f58] disabled:opacity-50">
          {busy ? <Loader2 size={15} className="animate-spin" /> : <UserCog size={15} />}
          {selected ? (current ? "Reassign" : "Assign") : "Unassign"}
        </button>
      </div>
      <p className="text-xs text-gray-500">
        "open" = requests currently assigned to that officer and not yet closed. Reassigning
        also moves a scheduled inspection to the new officer.
      </p>
      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          <AlertCircle size={18} className="mt-0.5 shrink-0" /> <span>{error}</span>
        </div>
      )}
    </form>
  );
}
