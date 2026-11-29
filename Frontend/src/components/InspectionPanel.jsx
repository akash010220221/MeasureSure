import { useState } from "react";
import {
  CalendarClock, MapPin, UserCheck, CheckCircle2, XCircle, Loader2, Trash2, Plus, AlertCircle,
} from "lucide-react";
import api, { parseApiError } from "../api";
import { useT, msg } from "../i18n";

const num = (v) => (v === null || v === undefined || v === "" ? "—" : Number(v).toString());
const signed = (v) => (Number(v) > 0 ? `+${num(v)}` : num(v));

const RESULT_STYLE = {
  pass:    { cls: "bg-green-100 text-green-800", Icon: CheckCircle2, label: msg("PASS") },
  fail:    { cls: "bg-red-100 text-red-800",     Icon: XCircle,      label: msg("FAIL") },
  pending: { cls: "bg-gray-100 text-gray-700",   Icon: CalendarClock, label: msg("PENDING") },
};

const INSPECTION_STATUS_STYLE = {
  scheduled: "bg-purple-100 text-purple-800",
  completed: "bg-blue-100 text-blue-800",
  cancelled: "bg-gray-200 text-gray-700",
};

function ResultBadge({ result }) {
  const { t } = useT();
  const { cls, Icon, label } = RESULT_STYLE[result] || RESULT_STYLE.pending;
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${cls}`}>
      <Icon size={13} aria-hidden="true" /> {t(label)}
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
export default function InspectionPanel({ inspection, unit, editable = false, canReschedule = false, onChange }) {
  const { t } = useT();
  const [reading, setReading] = useState({ reference_value: "", indicated_value: "", mpe: "" });
  const [notes, setNotes] = useState("");
  const [seal, setSeal] = useState("");
  const [showReschedule, setShowReschedule] = useState(false);
  const [rs, setRs] = useState({ when: "", location: "", reason: "" });
  const allPass = inspection.readings.length > 0 && inspection.readings.every((r) => r.within_mpe);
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
    run(() => api.post(`inspections/${inspection.id}/complete/`, { notes, seal_number: seal }));

  const reschedule = async (e) => {
    e.preventDefault();
    const ok = await run(() => api.post(`inspections/${inspection.id}/reschedule/`, {
      scheduled_at: new Date(rs.when).toISOString(), location: rs.location, reason: rs.reason,
    }));
    if (ok) {
      setShowReschedule(false);
      setRs({ when: "", location: "", reason: "" });
    }
  };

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
        <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase ${INSPECTION_STATUS_STYLE[inspection.status] || ""}`}>
          {t(inspection.status_display)}
        </span>
        {inspection.status === "completed" && <ResultBadge result={inspection.result} />}
      </div>
      {inspection.mpe_factor > 1 && (
        <p className="rounded-lg bg-blue-50 px-3 py-2 text-xs text-blue-800">{t("In-service inspection: the maximum permissible error is")}{" "}{inspection.mpe_factor}{t("× the initial-verification MPE (OIML R 76).")}</p>
      )}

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
              <th className="pb-2 pr-4">{t("Reference")}{u}</th>
              <th className="pb-2 pr-4">{t("Indicated")}{u}</th>
              <th className="pb-2 pr-4">{t("Error")}{u}</th>
              <th className="pb-2 pr-4">{t("MPE (±)")}{u}</th>
              <th className="pb-2 pr-4">{t("Result")}</th>
              {canEdit && <th className="pb-2" />}
            </tr>
          </thead>
          <tbody className="tabular-nums">
            {inspection.readings.length === 0 && (
              <tr><td colSpan={6} className="py-3 text-gray-400">{t("No readings recorded yet.")}</td></tr>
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
                      <CheckCircle2 size={15} aria-hidden="true" />{" "}{t("Within MPE")}</span>
                  ) : (
                    <span className="inline-flex items-center gap-1 font-medium text-red-700">
                      <XCircle size={15} aria-hidden="true" />{" "}{t("Exceeds MPE")}</span>
                  )}
                </td>
                {canEdit && (
                  <td className="py-2 text-right">
                    <button onClick={() => removeReading(r.id)} disabled={busy}
                      aria-label={t("Delete reading at {value}", { value: num(r.reference_value) })}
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
                {t(label)}{unit ? ` (${unit})` : ""}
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
            {busy ? <Loader2 size={15} className="animate-spin" /> : <Plus size={15} />}{" "}{t("Add Reading")}</button>
        </form>
      )}

      {/* Complete */}
      {canEdit && (
        <div className="space-y-3 border-t pt-4">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-[16rem_1fr]">
            <div>
              <label htmlFor="insp-seal" className="mb-1 block text-sm font-medium text-gray-700">{t("Seal / stamp no.")}{" "}{allPass && <span className="text-red-500">*</span>}
              </label>
              <input id="insp-seal" value={seal} onChange={(e) => setSeal(e.target.value)}
                maxLength={50} placeholder={t("e.g. LM/OD/2026/0042")} className={inputCls} />
              {fieldErrors.seal_number && <p className="mt-1 text-xs text-red-600">{fieldErrors.seal_number}</p>}
            </div>
            <div>
              <label htmlFor="insp-notes" className="mb-1 block text-sm font-medium text-gray-700">{t("Inspection notes (optional)")}</label>
              <textarea id="insp-notes" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)}
                placeholder={t("Test weights used, observations…")} className={inputCls} />
            </div>
          </div>
          <button onClick={complete} disabled={busy || inspection.readings.length === 0}
            className="inline-flex items-center gap-2 rounded-lg bg-green-700 px-5 py-2 text-sm
                       font-semibold text-white hover:bg-green-800 disabled:opacity-50">
            <CheckCircle2 size={16} />{" "}{t("Complete Inspection")}</button>
          <p className="text-xs text-gray-500">{t("The result is PASS only if every reading is within its MPE. If it passes, enter the number of the seal you fitted - it is printed on the certificate. Readings cannot be changed after completion.")}</p>
        </div>
      )}

      {/* Reschedule (officer, while scheduled) */}
      {canEdit && canReschedule && (
        showReschedule ? (
          <form onSubmit={reschedule} className="space-y-3 rounded-xl bg-purple-50 p-4">
            <p className="text-sm font-semibold text-purple-900">{t("Reschedule inspection")}</p>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="rs-when" className="mb-1 block text-xs font-medium text-gray-700">{t("New date & time *")}</label>
                <input id="rs-when" type="datetime-local" required value={rs.when}
                  onChange={(e) => setRs({ ...rs, when: e.target.value })} className={inputCls} />
                {fieldErrors.scheduled_at && <p className="mt-1 text-xs text-red-600">{fieldErrors.scheduled_at}</p>}
              </div>
              <div>
                <label htmlFor="rs-loc" className="mb-1 block text-xs font-medium text-gray-700">{t("Location (leave blank to keep)")}</label>
                <input id="rs-loc" value={rs.location} onChange={(e) => setRs({ ...rs, location: e.target.value })}
                  placeholder={inspection.location} className={inputCls} />
              </div>
            </div>
            <div>
              <label htmlFor="rs-reason" className="mb-1 block text-xs font-medium text-gray-700">{t("Reason (sent to the applicant)")}</label>
              <input id="rs-reason" value={rs.reason} onChange={(e) => setRs({ ...rs, reason: e.target.value })}
                placeholder={t("e.g. Officer on field duty that day")} className={inputCls} />
            </div>
            <div className="flex gap-2">
              <button type="submit" disabled={busy}
                className="inline-flex items-center gap-2 rounded-lg bg-purple-700 px-4 py-2 text-sm font-semibold text-white hover:bg-purple-800 disabled:opacity-60">
                {busy && <Loader2 size={15} className="animate-spin" />}{" "}{t("Save new time")}</button>
              <button type="button" onClick={() => setShowReschedule(false)}
                className="rounded-lg px-4 py-2 text-sm text-gray-700 hover:bg-purple-100">{t("Cancel")}</button>
            </div>
          </form>
        ) : (
          <button onClick={() => setShowReschedule(true)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-purple-300 px-4 py-2 text-sm font-medium text-purple-800 hover:bg-purple-50">
            <CalendarClock size={15} />{" "}{t("Reschedule inspection")}</button>
        )
      )}

      {inspection.seal_number && (
        <p className="text-sm text-gray-700">
          <span className="font-medium">{t("Seal / stamp no.:")}</span>{" "}
          <span className="font-mono">{inspection.seal_number}</span>
        </p>
      )}

      {inspection.notes && (
        <p className="rounded-lg bg-gray-50 px-3 py-2 text-sm text-gray-700">
          <span className="font-medium">{t("Notes:")}</span> {inspection.notes}
        </p>
      )}
    </div>
  );
}
