import { useState } from "react";
import { Undo2, Loader2, AlertCircle } from "lucide-react";
import api, { parseApiError } from "../api";
import { useT } from "../i18n";

/** Applicant's "withdraw this request" control, with an in-page confirmation step. */
export default function WithdrawPanel({ vr, onDone }) {
  const { t } = useT();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (!vr.permissions?.withdraw) return null;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post(`verification-requests/${vr.id}/withdraw/`, { reason });
      setOpen(false);
      onDone(data);
    } catch (err) {
      setError(parseApiError(err).message);
    } finally {
      setBusy(false);
    }
  };

  if (!open) {
    return (
      <button onClick={() => setOpen(true)}
        className="inline-flex items-center gap-1.5 rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-100">
        <Undo2 size={15} />{" "}{t("Withdraw this request")}</button>
    );
  }

  return (
    <form onSubmit={submit} className="space-y-3 rounded-xl border border-red-200 bg-red-50 p-4">
      <p className="text-sm font-semibold text-red-900">{t("Withdraw")}{" "}{vr.reference}?</p>
      <p className="text-sm text-red-800">{t("The request will be closed and any scheduled inspection cancelled. A paid fee is not refunded automatically. You can apply again later.")}</p>
      <div>
        <label htmlFor="wd-reason" className="mb-1 block text-xs font-medium text-red-900">{t("Reason (optional)")}</label>
        <input id="wd-reason" value={reason} onChange={(e) => setReason(e.target.value)}
          placeholder={t("e.g. Instrument sold / no longer in use")}
          className="w-full rounded-lg border border-red-200 bg-white px-3 py-2 text-sm focus:border-red-400 focus:outline-none" />
      </div>
      {error && (
        <p role="alert" className="flex items-start gap-1 text-sm text-red-700">
          <AlertCircle size={16} className="mt-0.5 shrink-0" /> {error}
        </p>
      )}
      <div className="flex gap-2">
        <button type="submit" disabled={busy}
          className="inline-flex items-center gap-2 rounded-lg bg-red-700 px-4 py-2 text-sm font-semibold text-white hover:bg-red-800 disabled:opacity-60">
          {busy && <Loader2 size={15} className="animate-spin" />}{" "}{t("Yes, withdraw")}</button>
        <button type="button" onClick={() => setOpen(false)}
          className="rounded-lg px-4 py-2 text-sm text-gray-700 hover:bg-red-100">{t("Keep request")}</button>
      </div>
    </form>
  );
}
