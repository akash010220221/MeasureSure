import { useState } from "react";
import {
  CalendarClock, MapPin, UserCheck, CheckCircle2, XCircle, Loader2, Trash2, Plus, AlertCircle,
} from "lucide-react";
import api, { parseApiError } from "../api";

const num = (v) => (v === null || v === undefined || v === "" ? "—" : Number(v).toString());
const signed = (v) => (Number(v) > 0 ? `+${num(v)}` : num(v));

const RESULT_STYLE = {
  pass:    { cls: "bg-green-100 text-green-800", Icon: CheckCircle2, label: "PASS" },
  fail:    { cls: "bg-red-100 text-red-800",     Icon: XCircle,      label: "FAIL" },
  pending: { cls: "bg-gray-100 text-gray-700",   Icon: CalendarClock, label: "PENDING" },
};

const INSPECTION_STATUS_STYLE = {
  scheduled: "bg-purple-100 text-purple-800",
  completed: "bg-blue-100 text-blue-800",
  cancelled: "bg-gray-200 text-gray-700",
};

function ResultBadge({ result }) {
  const { cls, Icon, label } = RESULT_STYLE[result] || RESULT_STYLE.pending;
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      <Icon size={13} aria-hidden="true" /> {label}
    </span>
  );
}

const inputCls =
  "w-full rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-800 " +
  "placeholder:text-gray-400 focus:border-[#1a3a6b] focus:outline-none focus:ring-2 " +
  "focus:ring-[#1a3a6b]/20";

/**
 * Inspection details + test readings.
 * `editable` (officer) enables adding/removing readings and completing the inspection;
 * `onChange` is called after any change so the parent can reload the request.
 */
export default function InspectionPanel({ inspection, unit, editable = false, onChange }) {
  const [reading, setReading] = useState({ reference_value: "", indicated_value: "", mpe: "" });
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});

  const canEdit = editable && inspection.status === "scheduled";
  const u = unit ? ` ${unit}` : "";

  const run = async (fn) => {
    setBusy(true);
    setError("");
    setFieldErrors({});
    try {
      await fn();
      await onChange?.();
      return true;
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setError(message);
      setFieldErrors(fields);
      return false;
    } finally {
      setBusy(false);
    }
  };

  const addReading = async (e) => {
    e.preventDefault();
    const payload = { reference_value: reading.reference_value, indicated_value: reading.indicated_value };
    if (reading.mpe !== "") payload.mpe = reading.mpe;
    const ok = await run(() => api.post(`inspections/${inspection.id}/readings/`, payload));
    if (ok) setReading({ reference_value: "", indicated_value: "", mpe: "" });
  };

  const removeReading = (id) =>
    run(() => api.delete(`inspections/${inspection.id}/readings/${id}/`));

  const complete = () =>
    run(() => api.post(`inspections/${inspection.id}/complete/`, { notes }));

  return (
    <div className="space-y-5">
      {/* Summary */}
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm text-gray-700">
        <span className="inline-flex items-center gap-1.5">
          <CalendarClock size={16} className="text-gray-400" />
          {new Date(inspection.scheduled_at).toLocaleString()}
        </span>
        {inspection.location && (
          <span className="inline-flex items-center gap-1.5">
            <MapPin size={16} className="text-gray-400" /> {inspection.location}
          </span>
        )}
        <span className="inline-flex items-center gap-1.5">
          <UserCheck size={16} className="text-gray-400" /> {inspection.officer_name}
        </span>
        <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${INSPECTION_STATUS_STYLE[inspection.status] || ""}`}>
          {inspection.status_display.toUpperCase()}
        </span>
        {inspection.status === "completed" && <ResultBadge result={inspection.result} />}
      </div>

      {error && (
        <div role="alert" className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          <AlertCircle size={18} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Readings */}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[560px] text-left text-sm">
          <thead>
            <tr className="border-b text-xs uppercase text-gray-400">
              <th className="pb-2 pr-4">Reference{u}</th>
              <th className="pb-2 pr-4">Indicated{u}</th>
              <th className="pb-2 pr-4">Error{u}</th>
              <th className="pb-2 pr-4">MPE (±){u}</th>
              <th className="pb-2 pr-4">Result</th>
              {canEdit && <th className="pb-2" />}
            </tr>
          </thead>
          <tbody className="tabular-nums">
            {inspection.readings.length === 0 && (
              <tr><td colSpan={6} className="py-3 text-gray-400">No readings recorded yet.</td></tr>
            )}
            {inspection.readings.map((r) => (
              <tr key={r.id} className="border-b last:border-0">
                <td className="py-2 pr-4">{num(r.reference_value)}</td>
                <td className="py-2 pr-4">{num(r.indicated_value)}</td>
                <td className="py-2 pr-4">{signed(r.error)}</td>
                <td className="py-2 pr-4">{num(r.mpe)}</td>
                <td className="py-2 pr-4">
                  {r.within_mpe ? (
                    <span className="inline-flex items-center gap-1 text-green-700">
                      <CheckCircle2 size={15} aria-hidden="true" /> Within MPE
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 font-medium text-red-700">
                      <XCircle size={15} aria-hidden="true" /> Exceeds MPE
                    </span>
                  )}
                </td>
                {canEdit && (
                  <td className="py-2 text-right">
                    <button onClick={() => removeReading(r.id)} disabled={busy}
                      aria-label={`Delete reading at ${num(r.reference_value)}`}
                      className="rounded p-1 text-gray-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-50">
                      <Trash2 size={15} />
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Add reading */}
      {canEdit && (
        <form onSubmit={addReading} className="grid grid-cols-1 items-end gap-3 rounded-xl bg-gray-50 p-4 sm:grid-cols-4">
          {[
            ["reference_value", "Reference value", "e.g. 10", true],
            ["indicated_value", "Indicated value", "e.g. 10.01", true],
            ["mpe", "MPE (±)", inspection.auto_mpe ? "Auto (OIML R 76)" : "Required", !inspection.auto_mpe],
          ].map(([name, label, placeholder, required]) => (
            <div key={name}>
              <label htmlFor={`rd-${name}`} className="mb-1 block text-xs font-medium text-gray-600">
                {label}{unit ? ` (${unit})` : ""}
              </label>
              <input id={`rd-${name}`} type="number" step="any" inputMode="decimal"
                min={name === "indicated_value" ? undefined : "0"}
                required={required} placeholder={placeholder}
                value={reading[name]}
                onChange={(e) => setReading({ ...reading, [name]: e.target.value })}
                className={inputCls} />
              {fieldErrors[name] && <p className="mt-1 text-xs text-red-600">{fieldErrors[name]}</p>}
            </div>
          ))}
          <button type="submit" disabled={busy}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-[#1a3a6b] px-4 py-2
                       text-sm font-medium text-white hover:bg-[#152f58] disabled:opacity-60">
            {busy ? <Loader2 size={15} className="animate-spin" /> : <Plus size={15} />} Add Reading
          </button>
        </form>
      )}

      {/* Complete */}
      {canEdit && (
        <div className="space-y-3 border-t pt-4">
          <label htmlFor="insp-notes" className="block text-sm font-medium text-gray-700">
            Inspection notes (optional)
          </label>
          <textarea id="insp-notes" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)}
            placeholder="Seals checked, test weights used, observations…" className={inputCls} />
          <button onClick={complete} disabled={busy || inspection.readings.length === 0}
            className="inline-flex items-center gap-2 rounded-lg bg-green-700 px-5 py-2 text-sm
                       font-semibold text-white hover:bg-green-800 disabled:opacity-50">
            <CheckCircle2 size={16} /> Complete Inspection
          </button>
          <p className="text-xs text-gray-500">
            The result is PASS only if every reading is within its MPE. Readings cannot be
            changed after completion.
          </p>
        </div>
      )}

      {inspection.notes && (
        <p className="rounded-lg bg-gray-50 px-3 py-2 text-sm text-gray-700">
          <span className="font-medium">Notes:</span> {inspection.notes}
        </p>
      )}
    </div>
  );
}
