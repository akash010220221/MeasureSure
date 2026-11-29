import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import CountUp from "../components/ui/CountUp";
import {
  Scale, Clock, CheckCircle2, XCircle, FileText, RefreshCw, Loader2,
  AlertCircle, ChevronRight,
} from "lucide-react";
import api, { parseApiError } from "../api";
import { useAuth } from "../context/AuthContext";
import StatusBadge from "../components/StatusBadge";
import { CertificateStatusBadge, DownloadCertificateButton, ExpiryText } from "../components/CertificateCard";
import { formatCapacity } from "../constants/instrument";
import Loading, { SkeletonRows, SkeletonTiles, SkeletonText } from "../components/ui/Skeleton";
import { useT } from "../i18n";

const OPEN_STATUSES = ["submitted", "under_review", "inspection_scheduled"];

async function fetchDashboardData() {
  const [inst, reqs] = await Promise.all([
    api.get("instruments/"),
    api.get("verification-requests/"),
  ]);
  return { instruments: inst.data, requests: reqs.data };
}

// Number in the text ink; the icon + label carry the meaning, colour is secondary
function StatTile({ icon: Icon, label, value, iconClass }) {
  const { t } = useT();
  return (
    <div className="card card-hover spotlight group flex items-center gap-4 p-5">
      <div className={`icon-pop flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${iconClass}`}>
        <Icon size={22} aria-hidden="true" />
      </div>
      <div>
        <p className="font-display text-2xl font-bold tabular-nums text-ink"><CountUp value={value} /></p>
        <p className="text-sm text-slate-500">{t(label)}</p>
      </div>
    </div>
  );
}

export default function ApplicantDashboard() {
  const { t } = useT();
  const { user } = useAuth();
  const [instruments, setInstruments] = useState([]);
  const [requests, setRequests] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState("");
  const [busyId, setBusyId] = useState(null);   // instrument being re-submitted
  const [notice, setNotice] = useState(null);   // { type: "success" | "error", text }

  const applyData = useCallback(({ instruments, requests }) => {
    setInstruments(instruments);
    setRequests(requests);
    setLoadError("");
  }, []);

  useEffect(() => {
    let cancelled = false;
    fetchDashboardData()
      .then((data) => !cancelled && applyData(data))
      .catch((err) => !cancelled && setLoadError(parseApiError(err).message))
      .finally(() => !cancelled && setLoading(false));
    return () => { cancelled = true; };
  }, [applyData]);

  const reload = () =>
    fetchDashboardData()
      .then(applyData)
      .catch((err) => setLoadError(parseApiError(err).message));

  const requestReverification = async (instrument) => {
    setBusyId(instrument.id);
    setNotice(null);
    try {
      const { data } = await api.post(`instruments/${instrument.id}/request-verification/`);
      setNotice({
        type: "success",
        text: t("Re-verification requested for {name}. Reference {ref}.", { name: instrument.name, ref: data.reference }),
      });
      await reload();
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setNotice({ type: "error", text: fields.serial_number || message });
    } finally {
      setBusyId(null);
    }
  };

  const count = (pred) => requests.filter(pred).length;
  const stats = [
    { label: t("Instruments registered"), value: instruments.length, icon: Scale,
      iconClass: "bg-primary-soft text-primary" },
    { label: t("Requests in progress"), value: count((r) => OPEN_STATUSES.includes(r.status)),
      icon: Clock, iconClass: "bg-amber-100 text-amber-700" },
    { label: t("Approved"), value: count((r) => r.status === "approved"),
      icon: CheckCircle2, iconClass: "bg-green-100 text-green-700" },
    { label: t("Rejected"), value: count((r) => r.status === "rejected"),
      icon: XCircle, iconClass: "bg-red-100 text-red-700" },
  ];

  if (loading) {
    return (
      <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6"><Loading label={t("Loading your dashboard…")}><div className="space-y-6"><SkeletonText className="h-8 w-64" /><SkeletonTiles /><div className="card p-6"><SkeletonRows rows={5} /></div></div></Loading></div>
    );
  }

  return (
    <div className="bg-canvas px-4 py-10">
      <div className="mx-auto max-w-6xl space-y-8">

        {/* ── Header ── */}
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="page-title">{t("Welcome,")}{" "}{user.first_name || user.username}
            </h2>
            <p className="text-sm text-slate-500">{t("Your instruments and verification applications at a glance.")}</p>
          </div>
          <Link to="/submit"
            className="flex items-center gap-2 rounded-lg bg-primary px-5 py-2.5 text-sm
                       font-semibold text-white hover:bg-primary-hover">
            <FileText size={16} />{" "}{t("Register New Instrument")}</Link>
        </div>

        {loadError && (
          <div role="alert" className="flex items-start gap-2 rounded-lg bg-red-50 p-4 text-sm text-red-700">
            <AlertCircle size={18} className="mt-0.5 shrink-0" />
            <span>{loadError}</span>
          </div>
        )}

        {/* ── Stat tiles ── */}
        <div className="stagger grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {stats.map((s) => <StatTile key={t(s.label)} {...s} />)}
        </div>

        {notice && (
          <div role="status"
            className={`flex items-start gap-2 rounded-lg p-4 text-sm ${
              notice.type === "success" ? "bg-green-50 text-green-800" : "bg-red-50 text-red-700"}`}>
            {notice.type === "success"
              ? <CheckCircle2 size={18} className="mt-0.5 shrink-0" />
              : <AlertCircle size={18} className="mt-0.5 shrink-0" />}
            <span>{t(notice.text)}</span>
          </div>
        )}

        {/* ── My instruments ── */}
        <section className="rounded-xl border border-line bg-white p-6 shadow-card">
          <h3 className="mb-4 text-lg font-semibold text-slate-800">{t("My Instruments")}</h3>
          {instruments.length === 0 ? (
            <div className="flex flex-col items-center gap-3 py-8 text-center">
              <Scale size={36} className="text-slate-300" />
              <p className="text-sm text-slate-500">{t("You haven't registered any instruments yet.")}</p>
              <Link to="/submit"
                className="rounded-lg bg-primary px-5 py-2 text-sm font-medium text-white
                           hover:bg-primary-hover">{t("Apply for your first verification")}</Link>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px] text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-slate-400">
                    <th className="pb-2 pr-4">{t("Instrument")}</th>
                    <th className="pb-2 pr-4">{t("Serial No.")}</th>
                    <th className="pb-2 pr-4">{t("Capacity")}</th>
                    <th className="pb-2 pr-4">{t("Latest Request")}</th>
                    <th className="pb-2 pr-4">{t("Certificate")}</th>
                    <th className="pb-2 text-right">{t("Action")}</th>
                  </tr>
                </thead>
                <tbody className="stagger">
                  {instruments.map((inst) => (
                    <tr key={inst.id} className="border-b align-top last:border-0">
                      <td className="py-3 pr-4">
                        <p className="font-medium text-slate-800">{inst.name}</p>
                        <p className="text-xs text-slate-500">
                          {t(inst.category_display)}
                          {inst.accuracy_class && ` · ${inst.accuracy_class_display}`}
                        </p>
                      </td>
                      <td className="py-3 pr-4 font-mono text-xs text-slate-700">{inst.serial_number}</td>
                      <td className="py-3 pr-4 text-slate-600">{formatCapacity(inst) || "—"}</td>
                      <td className="py-3 pr-4">
                        {inst.latest_request ? (
                          <Link to={`/track?id=${inst.latest_request.id}`}
                            className="group inline-flex flex-col gap-1">
                            <StatusBadge status={inst.latest_request.status} />
                            <span className="text-xs text-slate-500 group-hover:underline">
                              {inst.latest_request.reference} ·{" "}
                              {new Date(inst.latest_request.created_at).toLocaleDateString()}
                            </span>
                          </Link>
                        ) : (
                          <span className="text-slate-400">{t("No requests")}</span>
                        )}
                      </td>
                      <td className="py-3 pr-4">
                        {inst.current_certificate ? (
                          <div className="flex flex-col items-start gap-1">
                            <CertificateStatusBadge status={inst.current_certificate.status}
                              label={t(inst.current_certificate.status_display)} />
                            <span className="font-mono text-xs text-slate-600">
                              {inst.current_certificate.certificate_number}
                            </span>
                            <span className="text-xs text-slate-500">{t("until")}{" "}{new Date(inst.current_certificate.valid_until).toLocaleDateString()}
                            </span>
                            <ExpiryText certificate={inst.current_certificate} className="text-xs" />
                            <DownloadCertificateButton certificate={inst.current_certificate} compact />
                          </div>
                        ) : (
                          <span className="text-slate-400">—</span>
                        )}
                      </td>
                      <td className="py-3 text-right">
                        {inst.has_open_request ? (
                          <span className="text-xs text-slate-400">{t("Request in progress")}</span>
                        ) : (
                          <button
                            onClick={() => requestReverification(inst)}
                            disabled={busyId !== null}
                            className="inline-flex items-center gap-1.5 rounded-lg border
                                       border-line px-3 py-1.5 text-xs font-medium
                                       text-ink hover:bg-canvas disabled:opacity-50">
                            {busyId === inst.id
                              ? <Loader2 size={14} className="animate-spin" />
                              : <RefreshCw size={14} />}
                            {inst.request_count ? t("Request Re-verification") : t("Request Verification")}
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        {/* ── Recent requests ── */}
        <section className="rounded-xl border border-line bg-white p-6 shadow-card">
          <div className="mb-4 flex items-center justify-between">
            <h3 className="text-lg font-semibold text-slate-800">{t("Recent Requests")}</h3>
            {requests.length > 0 && (
              <Link to="/track" className="text-sm font-medium text-primary hover:underline">{t("View all")}</Link>
            )}
          </div>
          {requests.length === 0 ? (
            <p className="text-sm text-slate-400">{t("No requests yet.")}</p>
          ) : (
            <ul className="stagger divide-y">
              {requests.slice(0, 5).map((r) => (
                <li key={r.id}>
                  <Link to={`/track?id=${r.id}`}
                    className="flex items-center gap-4 py-3 hover:bg-slate-50">
                    <span className="w-16 shrink-0 font-medium text-slate-800">{r.reference}</span>
                    <span className="flex-1 truncate text-slate-600">{r.instrument_detail?.name}</span>
                    <StatusBadge status={r.status} />
                    <span className="hidden w-24 text-right text-xs text-slate-500 sm:block">
                      {new Date(r.updated_at).toLocaleDateString()}
                    </span>
                    <ChevronRight size={16} className="text-slate-300" />
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </div>
  );
}
