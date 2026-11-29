import { useState } from "react";
import { IndianRupee, Loader2, CheckCircle2, XCircle, BadgePercent, AlertCircle } from "lucide-react";
import api, { parseApiError } from "../api";
import { FEE_STATUS_COLORS } from "../constants/status";
import { useT } from "../i18n";

const inputCls =
  "w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm text-gray-800 " +
  "focus:border-[#1a3a6b] focus:outline-none focus:ring-2 focus:ring-[#1a3a6b]/20";

function FeeBadge({ status, label }) {
  const { t } = useT();
  return (
    <span className={`inline-block rounded-full px-2.5 py-0.5 text-xs font-semibold uppercase ${FEE_STATUS_COLORS[status] || ""}`}>
      {t(label)}
    </span>
  );
}

const today = () => new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD in local time

/** Fee status + the actions the current user may take. `vr` is the request detail. */
export default function FeePanel({ vr, onDone }) {
  const { t } = useT();
  const p = vr.permissions || {};
  const [form, setForm] = useState({ reference: "", payment_date: today() });
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  if (vr.fee_status === "not_required") {
    return <p className="text-sm text-gray-500">{t("No verification fee applies to this instrument category.")}</p>;
  }

  const run = async (key, path, body) => {
    setBusy(key);
    setError("");
    try {
      const { data } = await api.post(path, body);
      setNote("");
      onDone(data);
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setError(fields.reference || fields.payment_date || fields.note || message);
    } finally {
      setBusy("");
    }
  };

  const submitPayment = (e) => {
    e.preventDefault();
    run("pay", `verification-requests/${vr.id}/payment/`, form);
  };
  const review = (action) =>
    run(action, `verification-requests/${vr.id}/payment/review/`, { action, note });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <span className="inline-flex items-center gap-1 text-2xl font-bold text-gray-900">
          <IndianRupee size={20} aria-hidden="true" />{Number(vr.fee_amount).toLocaleString("en-IN")}
        </span>
        <FeeBadge status={vr.fee_status} label={t(vr.fee_status_display)} />
      </div>

      {vr.payment_reference && (
        <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-sm sm:grid-cols-[10rem_1fr]">
          <dt className="text-gray-500">{t("Payment reference")}</dt>
          <dd className="font-mono text-gray-800">{vr.payment_reference}</dd>
          <dt className="text-gray-500">{t("Paid on")}</dt>
          <dd className="text-gray-800">{vr.payment_date ? new Date(vr.payment_date).toLocaleDateString() : "—"}</dd>
        </dl>
      )}
      {vr.fee_note && (
        <p className="rounded-lg bg-gray-50 px-3 py-2 text-sm text-gray-700">
          <span className="font-medium">{t("Officer's note:")}</span> {vr.fee_note}
        </p>
      )}

      {/* Applicant: enter challan / UTR */}
      {p.submit_payment && (
        <form onSubmit={submitPayment} className="space-y-3 rounded-xl bg-amber-50 p-4">
          {vr.payment_instructions && <p className="text-sm text-amber-900">{vr.payment_instructions}</p>}
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="pay-ref" className="mb-1 block text-xs font-medium text-gray-700">{t("Challan / UTR / transaction no.")}{" "}<span className="text-red-500">*</span>
              </label>
              <input id="pay-ref" required maxLength={100} value={form.reference}
                onChange={(e) => setForm({ ...form, reference: e.target.value })} className={inputCls} />
            </div>
            <div>
              <label htmlFor="pay-date" className="mb-1 block text-xs font-medium text-gray-700">{t("Payment date")}</label>
              <input id="pay-date" type="date" required max={today()} value={form.payment_date}
                onChange={(e) => setForm({ ...form, payment_date: e.target.value })} className={inputCls} />
            </div>
          </div>
          <button type="submit" disabled={busy === "pay"}
            className="inline-flex items-center gap-2 rounded-lg bg-[#1a3a6b] px-4 py-2 text-sm font-semibold text-white hover:bg-[#152f58] disabled:opacity-60">
            {busy === "pay" && <Loader2 size={15} className="animate-spin" />}{" "}{t("Submit payment details")}</button>
        </form>
      )}
      {vr.fee_status === "submitted" && !p.review_payment && !p.waive_fee && (
        <p className="text-sm text-blue-800">{t("Payment details submitted - waiting for the officer to confirm them.")}</p>
      )}

      {/* Officer / admin: confirm, reject, waive */}
      {(p.review_payment || p.waive_fee) && (
        <div className="space-y-3 rounded-xl bg-gray-50 p-4">
          <div>
            <label htmlFor="fee-note" className="mb-1 block text-xs font-medium text-gray-700">{t("Note for the applicant (required to reject or waive)")}</label>
            <input id="fee-note" value={note} onChange={(e) => setNote(e.target.value)}
              placeholder={t("e.g. UTR not found in bank statement")} className={inputCls} />
          </div>
          <div className="flex flex-wrap gap-2">
            {p.review_payment && (
              <>
                <button onClick={() => review("confirm")} disabled={!!busy}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-green-700 px-4 py-2 text-sm font-semibold text-white hover:bg-green-800 disabled:opacity-60">
                  {busy === "confirm" ? <Loader2 size={15} className="animate-spin" /> : <CheckCircle2 size={15} />}{" "}{t("Confirm payment")}</button>
                <button onClick={() => review("reject")} disabled={!!busy}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-red-300 bg-white px-4 py-2 text-sm font-semibold text-red-700 hover:bg-red-50 disabled:opacity-60">
                  {busy === "reject" ? <Loader2 size={15} className="animate-spin" /> : <XCircle size={15} />}{" "}{t("Not received")}</button>
              </>
            )}
            {p.waive_fee && (
              <button onClick={() => review("waive")} disabled={!!busy}
                className="inline-flex items-center gap-1.5 rounded-lg border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-100 disabled:opacity-60">
                {busy === "waive" ? <Loader2 size={15} className="animate-spin" /> : <BadgePercent size={15} />}{" "}{t("Waive fee")}</button>
            )}
          </div>
        </div>
      )}

      {error && (
        <p role="alert" className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          <AlertCircle size={16} className="mt-0.5 shrink-0" /> {error}
        </p>
      )}
    </div>
  );
}
