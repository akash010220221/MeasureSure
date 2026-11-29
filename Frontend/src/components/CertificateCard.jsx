import { useState } from "react";
import { Link } from "react-router-dom";
import {
  Award, Download, Loader2, ShieldCheck, ShieldAlert, ShieldX, Clock, AlertCircle, ExternalLink,
} from "lucide-react";
import api, { downloadCertificatePdf, parseApiError } from "../api";
import { CERT_STATUS_COLORS } from "../constants/status";

const STATUS_ICON = { valid: ShieldCheck, expired: Clock, superseded: ShieldAlert, revoked: ShieldX };

export function CertificateStatusBadge({ status, label }) {
  const Icon = STATUS_ICON[status] || ShieldAlert;
  return (
    <span className={`inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5
                      text-xs font-semibold ${CERT_STATUS_COLORS[status] || "bg-gray-100 text-gray-700"}`}>
      <Icon size={13} aria-hidden="true" /> {(label || status).toUpperCase()}
    </span>
  );
}

// Within this many days of expiry the certificate is flagged as due for re-verification
const EXPIRY_WARNING_DAYS = 30;

/** "Expires in N days" / "Expired" text for a certificate summary, or null if not relevant. */
export function ExpiryText({ certificate, className = "" }) {
  const days = certificate.days_left;
  if (certificate.status === "expired") {
    return <span className={`font-semibold text-red-700 ${className}`}>Expired · due for re-verification</span>;
  }
  if (certificate.status !== "valid" || days === undefined || days > EXPIRY_WARNING_DAYS) return null;
  const when = days === 0 ? "today" : days === 1 ? "tomorrow" : `in ${days} days`;
  return <span className={`font-semibold text-amber-700 ${className}`}>Expires {when}</span>;
}

function ExpiryNotice({ certificate }) {
  const show = certificate.status === "expired" ||
    (certificate.status === "valid" && certificate.days_left <= EXPIRY_WARNING_DAYS);
  if (!show) return null;
  const expired = certificate.status === "expired";
  return (
    <div role="status"
      className={`flex items-start gap-2 rounded-lg p-3 text-sm ${expired ? "bg-red-50 text-red-800" : "bg-amber-50 text-amber-900"}`}>
      <Clock size={18} className="mt-0.5 shrink-0" aria-hidden="true" />
      <span>
        <ExpiryText certificate={certificate} />.{" "}
        {expired
          ? "The instrument must not be used in trade until it is re-verified."
          : "Apply for re-verification now so the inspection can be done before it expires."}
      </span>
    </div>
  );
}

export function DownloadCertificateButton({ certificate, compact = false }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const download = async () => {
    setBusy(true);
    setError("");
    try {
      await downloadCertificatePdf(certificate.id, certificate.certificate_number);
    } catch {
      setError("Download failed. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <span className="inline-flex flex-col items-start gap-1">
      <button onClick={download} disabled={busy}
        aria-label={`Download certificate ${certificate.certificate_number}`}
        className={compact
          ? "inline-flex items-center gap-1 text-xs font-medium text-[#1a3a6b] hover:underline disabled:opacity-50"
          : "inline-flex items-center gap-2 rounded-lg bg-[#1a3a6b] px-4 py-2 text-sm font-semibold text-white hover:bg-[#152f58] disabled:opacity-60"}>
        {busy ? <Loader2 size={compact ? 13 : 16} className="animate-spin" /> : <Download size={compact ? 13 : 16} />}
        {compact ? "PDF" : "Download Certificate (PDF)"}
      </button>
      {error && <span role="alert" className="text-xs text-red-600">{error}</span>}
    </span>
  );
}

/**
 * Certificate summary for a request. `certificate` is the summary object from
 * the request detail API. `canRevoke` (admin) shows the revoke form.
 */
export default function CertificateCard({ certificate, canRevoke = false, onChange }) {
  const [showRevoke, setShowRevoke] = useState(false);
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const revoke = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api.post(`certificates/${certificate.id}/revoke/`, { reason });
      setShowRevoke(false);
      await onChange?.();
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setError(fields.reason || message);
    } finally {
      setBusy(false);
    }
  };

  const fmt = (d) => new Date(d).toLocaleDateString(undefined, { day: "2-digit", month: "short", year: "numeric" });

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <Award size={28} className="text-[#f4a700]" aria-hidden="true" />
        <div>
          <p className="font-mono text-lg font-semibold text-gray-900">{certificate.certificate_number}</p>
          <p className="text-sm text-gray-500">
            Valid {fmt(certificate.valid_from)} – {fmt(certificate.valid_until)}
          </p>
        </div>
        <CertificateStatusBadge status={certificate.status} label={certificate.status_display} />
      </div>

      <ExpiryNotice certificate={certificate} />

      <div className="flex flex-wrap items-center gap-4">
        <DownloadCertificateButton certificate={certificate} />
        <Link to={`/verify-certificate/${certificate.verification_code}`}
          className="inline-flex items-center gap-1 text-sm font-medium text-[#1a3a6b] hover:underline">
          <ExternalLink size={14} /> Public verification page
        </Link>
        {canRevoke && certificate.status !== "revoked" && !showRevoke && (
          <button onClick={() => setShowRevoke(true)}
            className="inline-flex items-center gap-1 rounded-lg border border-red-300 px-3 py-1.5
                       text-sm font-medium text-red-700 hover:bg-red-50">
            <ShieldX size={15} /> Revoke
          </button>
        )}
      </div>

      {showRevoke && (
        <form onSubmit={revoke} className="space-y-3 rounded-xl bg-red-50 p-4">
          <label htmlFor="revoke-reason" className="block text-sm font-medium text-red-900">
            Reason for revoking <span className="text-red-600">*</span>
          </label>
          <textarea id="revoke-reason" rows={2} required value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="e.g. Seal found tampered during market surveillance"
            className="w-full rounded-lg border border-red-200 bg-white px-3 py-2 text-sm
                       focus:border-red-400 focus:outline-none focus:ring-2 focus:ring-red-400/20" />
          <p className="text-xs text-red-800">
            Revoking can't be undone. The public verification page will show this certificate
            as REVOKED.
          </p>
          {error && (
            <p role="alert" className="flex items-start gap-1 text-sm text-red-700">
              <AlertCircle size={16} className="mt-0.5 shrink-0" /> {error}
            </p>
          )}
          <div className="flex gap-2">
            <button type="submit" disabled={busy}
              className="inline-flex items-center gap-2 rounded-lg bg-red-700 px-4 py-2 text-sm
                         font-semibold text-white hover:bg-red-800 disabled:opacity-60">
              {busy && <Loader2 size={15} className="animate-spin" />} Revoke certificate
            </button>
            <button type="button" onClick={() => setShowRevoke(false)}
              className="rounded-lg px-4 py-2 text-sm text-gray-700 hover:bg-red-100">
              Cancel
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
