import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  ShieldCheck, ShieldX, ShieldAlert, Clock, Search, Loader2, QrCode, SearchX,
} from "lucide-react";
import api, { parseApiError } from "../api";
import { useT, msg } from "../i18n";

// Big result banner per status: icon + headline + explanation (never colour alone)
const RESULT = {
  valid: {
    Icon: ShieldCheck, cls: "border-green-300 bg-green-50 text-green-900", iconCls: "text-green-600",
    title: msg("Valid certificate"),
    text: "This certificate is genuine and currently in force.",
  },
  expired: {
    Icon: Clock, cls: "border-amber-300 bg-amber-50 text-amber-900", iconCls: "text-amber-600",
    title: msg("Expired certificate"),
    text: "This certificate was genuine but its validity period has ended. The instrument is due for re-verification.",
  },
  superseded: {
    Icon: ShieldAlert, cls: "border-gray-300 bg-gray-50 text-gray-900", iconCls: "text-gray-500",
    title: msg("Superseded certificate"),
    text: "A newer certificate has been issued for this instrument. Ask the owner for the latest one.",
  },
  revoked: {
    Icon: ShieldX, cls: "border-red-300 bg-red-50 text-red-900", iconCls: "text-red-600",
    title: msg("Revoked certificate"),
    text: "This certificate has been revoked by the authority and is no longer valid.",
  },
};

const fmtDate = (d) =>
  d ? new Date(d).toLocaleDateString(undefined, { day: "2-digit", month: "short", year: "numeric" }) : "—";
const num = (v) => (v === null || v === undefined || v === "" ? null : Number(v).toString());

function Row({ label, children }) {
  const { t } = useT();
  return (
    <>
      <dt className="font-medium text-gray-500">{t(label)}</dt>
      <dd className="text-gray-900">{children || "—"}</dd>
    </>
  );
}

function Result({ cert }) {
  const { t } = useT();
  const r = RESULT[cert.status] || RESULT.revoked;
  const i = cert.instrument;
  const u = i.unit ? ` ${i.unit}` : "";
  const capacity = [
    num(i.max_capacity) && `Max ${num(i.max_capacity)}${u}`,
    num(i.min_capacity) && `Min ${num(i.min_capacity)}${u}`,
    num(i.scale_interval) && `e = ${num(i.scale_interval)}${u}`,
  ].filter(Boolean).join(", ");

  return (
    <div className="space-y-6">
      <div role="status" className={`flex items-start gap-4 rounded-2xl border-2 p-5 ${r.cls}`}>
        <r.Icon size={40} className={`shrink-0 ${r.iconCls}`} aria-hidden="true" />
        <div>
          <p className="text-xl font-bold">{t(r.title)}</p>
          <p className="mt-1 text-sm">{t(r.text)}</p>
          {cert.status === "revoked" && cert.revoked_at && (
            <p className="mt-1 text-sm">{t("Revoked on")}{" "}{fmtDate(cert.revoked_at)}.</p>
          )}
        </div>
      </div>

      <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow">
        <p className="mb-4 font-mono text-lg font-semibold text-[#1a3a6b]">{cert.certificate_number}</p>
        <dl className="grid grid-cols-1 gap-x-6 gap-y-2 text-sm sm:grid-cols-[10rem_1fr]">
          <Row label={t("Valid from")}>{fmtDate(cert.valid_from)}</Row>
          <Row label={t("Valid until")}>{fmtDate(cert.valid_until)}</Row>
          <Row label={t("Owner")}>
            {cert.owner.name}{cert.owner.organization && `, ${cert.owner.organization}`}
          </Row>
          <Row label={t("Instrument")}>{i.name} ({t(i.category_display)})</Row>
          <Row label={t("Manufacturer / Model")}>
            {[i.manufacturer, i.model_number].filter(Boolean).join(" / ")}
          </Row>
          <Row label={t("Serial number")}><span className="font-mono">{i.serial_number}</span></Row>
          <Row label={t("Accuracy class")}>{t(i.accuracy_class_display)}</Row>
          <Row label={t("Capacity")}>{capacity}</Row>
          {cert.inspection && (
            <Row label={t("Inspected on")}>
              {fmtDate(cert.inspection.date)}{" "}{"· "}{t("Result")}{": "}{cert.inspection.result === "pass" ? t("PASS") : cert.inspection.result === "fail" ? t("FAIL") : cert.inspection.result}
              {cert.inspection.verification_type && ` · ${cert.inspection.verification_type}`}
            </Row>
          )}
          {cert.inspection?.seal_number && (
            <Row label={t("Seal / stamp no.")}><span className="font-mono">{cert.inspection.seal_number}</span></Row>
          )}
        </dl>
        <p className="mt-4 text-xs text-gray-500">{t("Check that the serial number and seal number above match the plate and the seal on the physical instrument.")}</p>
      </div>
    </div>
  );
}

export default function VerifyCertificate() {
  const { t } = useT();
  const { code } = useParams();
  const navigate = useNavigate();

  // Lookup by QR code (URL) is automatic; by number + serial is a form
  const [byCode, setByCode] = useState({ code: null, cert: null, error: "" });
  const [form, setForm] = useState({ number: "", serial: "" });
  const [manual, setManual] = useState({ cert: null, error: "", busy: false });

  useEffect(() => {
    if (!code) return;
    let cancelled = false;
    api
      .get(`certificates/verify/${encodeURIComponent(code)}/`)
      .then(({ data }) => !cancelled && setByCode({ code, cert: data, error: "" }))
      .catch((err) => !cancelled && setByCode({
        code, cert: null,
        error: err.response?.status === 404
          ? "No certificate found for this QR code. It may be forged or mistyped."
          : parseApiError(err).message,
      }));
    return () => { cancelled = true; };
  }, [code]);

  const lookup = async (e) => {
    e.preventDefault();
    setManual({ cert: null, error: "", busy: true });
    try {
      const { data } = await api.get("certificates/verify/", {
        params: { number: form.number.trim(), serial: form.serial.trim() },
      });
      setManual({ cert: data, error: "", busy: false });
    } catch (err) {
      setManual({
        cert: null, busy: false,
        error: err.response?.status === 404
          ? "No certificate matches this number and serial number."
          : err.response?.status === 429
            ? "Too many attempts. Please wait a minute and try again."
            : parseApiError(err).message,
      });
    }
  };

  const loadingCode = code && byCode.code !== code;
  const inputCls =
    "w-full rounded-lg border border-gray-300 px-4 py-2.5 text-gray-800 placeholder:text-gray-400 " +
    "focus:border-[#1a3a6b] focus:outline-none focus:ring-2 focus:ring-[#1a3a6b]/20";

  return (
    <div className="bg-gray-50 px-4 py-10">
      <div className="mx-auto max-w-3xl space-y-8">
        <div>
          <h2 className="flex items-center gap-2 text-2xl font-bold text-[#1a3a6b]">
            <ShieldCheck size={26} />{" "}{t("Verify a Certificate")}</h2>
          <p className="text-sm text-gray-500">{t("Check whether a verification certificate is genuine and still valid. Scan the QR code on the certificate, or enter its number together with the instrument's serial number.")}</p>
        </div>

        {/* Result from QR link */}
        {code && (
          loadingCode ? (
            <p className="flex items-center gap-2 text-gray-500">
              <Loader2 size={18} className="animate-spin" />{" "}{t("Checking certificate…")}</p>
          ) : byCode.cert ? (
            <Result cert={byCode.cert} />
          ) : (
            <div role="alert" className="flex items-start gap-3 rounded-2xl border-2 border-red-300 bg-red-50 p-5 text-red-900">
              <SearchX size={32} className="shrink-0 text-red-600" />
              <div>
                <p className="font-bold">{t("Certificate not found")}</p>
                <p className="text-sm">{byCode.error}</p>
              </div>
            </div>
          )
        )}

        {/* Manual lookup */}
        <form onSubmit={lookup} className="space-y-4 rounded-2xl border border-gray-100 bg-white p-6 shadow">
          <h3 className="flex items-center gap-2 font-semibold text-gray-800">
            <Search size={18} /> {code ? t("Check another certificate") : t("Look up by certificate number")}
          </h3>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="v-number" className="mb-1.5 block text-sm font-medium text-gray-700">{t("Certificate number")}</label>
              <input id="v-number" required placeholder={t("e.g. MS-2026-000012")} value={form.number}
                onChange={(e) => setForm({ ...form, number: e.target.value })} className={inputCls} />
            </div>
            <div>
              <label htmlFor="v-serial" className="mb-1.5 block text-sm font-medium text-gray-700">{t("Instrument serial number")}</label>
              <input id="v-serial" required placeholder={t("As printed on the certificate")} value={form.serial}
                onChange={(e) => setForm({ ...form, serial: e.target.value })} className={inputCls} />
            </div>
          </div>
          <button type="submit" disabled={manual.busy}
            className="inline-flex items-center gap-2 rounded-lg bg-[#1a3a6b] px-6 py-2.5 text-sm
                       font-semibold text-white hover:bg-[#152f58] disabled:opacity-60">
            {manual.busy ? <Loader2 size={16} className="animate-spin" /> : <Search size={16} />}{" "}{t("Verify")}</button>
          {code && (
            <button type="button" onClick={() => navigate("/verify-certificate")}
              className="ml-3 text-sm text-gray-500 hover:underline">{t("Clear QR result")}</button>
          )}
          <p className="flex items-center gap-1 text-xs text-gray-400">
            <QrCode size={13} />{" "}{t("The QR code on every certificate opens this page automatically.")}</p>
        </form>

        {manual.error && (
          <div role="alert" className="flex items-start gap-3 rounded-2xl border-2 border-red-300 bg-red-50 p-5 text-red-900">
            <SearchX size={28} className="shrink-0 text-red-600" />
            <p className="text-sm">{manual.error}</p>
          </div>
        )}
        {manual.cert && <Result cert={manual.cert} />}

        <p className="text-center text-xs text-gray-400">{t("Are you the instrument owner?")}{" "}<Link to="/login" className="text-[#1a3a6b] hover:underline">{t("Sign in")}</Link>{" "}{t("to download your certificates.")}</p>
      </div>
    </div>
  );
}
