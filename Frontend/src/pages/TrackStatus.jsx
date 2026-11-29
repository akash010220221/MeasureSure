import { useState, useEffect } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Search, Loader2, FileText } from "lucide-react";
import api, { parseApiError } from "../api";
import { useAuth } from "../context/AuthContext";
import StatusBadge from "../components/StatusBadge";
import StatusTimeline from "../components/StatusTimeline";
import InspectionPanel from "../components/InspectionPanel";
import CertificateCard from "../components/CertificateCard";
import Pager from "../components/Pager";
import DocumentsPanel from "../components/DocumentsPanel";
import FeePanel from "../components/FeePanel";
import WithdrawPanel from "../components/WithdrawPanel";
import { formatCapacity } from "../constants/instrument";
import { useT } from "../i18n";

export default function TrackStatus() {
  const { t } = useT();
  const { user } = useAuth();
  const isStaff = user.role === "officer" || user.role === "admin";

  // The selected request lives in the URL (?id=12) so it can be linked to
  const [searchParams, setSearchParams] = useSearchParams();
  const activeId = searchParams.get("id") || "";

  const [requestId, setRequestId] = useState(activeId ? `VR-${activeId}` : "");
  const [lookup, setLookup] = useState({ id: "", data: null, error: "" });
  const [listPage, setListPage] = useState(1);
  const [list, setList] = useState({ page: null, data: null, error: "" });
  const requests = list.data?.results || [];
  const listError = list.error;
  const listLoading = list.page !== listPage && !list.data;

  const isCurrent = activeId && lookup.id === activeId;
  const result = isCurrent ? lookup.data : null;
  const error = isCurrent ? lookup.error : "";
  const loading = Boolean(activeId) && !isCurrent;

  // Applicants get only their own requests; officers/admins get all (enforced by the API)
  useEffect(() => {
    let cancelled = false;
    api
      .get("verification-requests/", { params: { page: listPage, page_size: 10 } })
      .then(({ data }) => !cancelled && setList({ page: listPage, data, error: "" }))
      .catch((err) => !cancelled && setList({ page: listPage, data: null, error: parseApiError(err).message }));
    return () => { cancelled = true; };
  }, [listPage]);

  // Load the request named in the URL
  useEffect(() => {
    if (!activeId) return;
    let cancelled = false;
    api
      .get(`verification-requests/${encodeURIComponent(activeId)}/`)
      .then(({ data }) => !cancelled && setLookup({ id: activeId, data, error: "" }))
      .catch((err) => !cancelled && setLookup({
        id: activeId,
        data: null,
        error: err.response?.status === 404
          ? "No request with that ID was found in your account."
          : parseApiError(err).message,
      }));
    return () => { cancelled = true; };
  }, [activeId]);

  // After an action (withdraw, payment, upload) show the updated request and list row
  const replaceResult = (data) => {
    setLookup({ id: String(data.id), data, error: "" });
    setList((prev) => prev.data ? {
      ...prev,
      data: { ...prev.data, results: prev.data.results.map((r) => (r.id === data.id ? { ...r, ...data } : r)) },
    } : prev);
  };
  const reloadResult = () =>
    api.get(`verification-requests/${encodeURIComponent(activeId)}/`).then(({ data }) => replaceResult(data));

  const showRequest = (id) => {
    setRequestId(`VR-${id}`);
    setSearchParams({ id: String(id) });
  };

  const handleSearch = (e) => {
    e.preventDefault();
    const id = requestId.trim().replace(/^VR-/i, "");
    if (id) setSearchParams({ id });
  };

  return (
    <div className="bg-gray-50 px-4 py-10">
      <div className="mx-auto max-w-4xl">
        <h2 className="mb-1 text-2xl font-bold text-[#1a3a6b]">
          {isStaff ? t("All Verification Requests") : t("Track Your Applications")}
        </h2>
        <p className="mb-8 text-sm text-gray-500">{t("Search by request ID or pick one from the list below.")}</p>

        {/* Search by ID */}
        <form onSubmit={handleSearch}
          className="mb-6 flex gap-3 rounded-2xl border border-gray-100 bg-white p-5 shadow">
          <input
            value={requestId}
            onChange={(e) => setRequestId(e.target.value)}
            placeholder={t("Enter Request ID (e.g. VR-12)")}
            aria-label={t("Request ID")}
            className="flex-1 rounded-lg border border-gray-300 px-4 py-2.5 text-gray-800
                       placeholder:text-gray-400 focus:border-[#1a3a6b] focus:outline-none
                       focus:ring-2 focus:ring-[#1a3a6b]/20"
          />
          <button type="submit" disabled={loading}
            className="flex items-center gap-2 rounded-lg bg-[#1a3a6b] px-5 text-white
                       hover:bg-[#152f58] disabled:opacity-60">
            {loading ? <Loader2 size={18} className="animate-spin" /> : <Search size={18} />}{t("Search")}</button>
        </form>

        {error && (
          <p role="alert" className="mb-6 rounded-lg bg-red-50 p-4 text-sm text-red-700">{error}</p>
        )}

        {/* Single result */}
        {result && (
          <div className="mb-8 rounded-2xl border border-gray-100 bg-white p-6 shadow">
            <h3 className="mb-4 text-lg font-semibold text-gray-800">{t("Request")}{" "}{result.reference}</h3>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
              <dt className="font-medium text-gray-500">{t("Instrument")}</dt>
              <dd>{result.instrument_detail?.name}</dd>
              <dt className="font-medium text-gray-500">{t("Category")}</dt>
              <dd>{t(result.instrument_detail?.category_display)}</dd>
              <dt className="font-medium text-gray-500">{t("Serial Number")}</dt>
              <dd>{result.instrument_detail?.serial_number}</dd>
              {result.instrument_detail?.accuracy_class && (
                <>
                  <dt className="font-medium text-gray-500">{t("Accuracy Class")}</dt>
                  <dd>{t(result.instrument_detail.accuracy_class_display)}</dd>
                </>
              )}
              {result.instrument_detail?.max_capacity && (
                <>
                  <dt className="font-medium text-gray-500">{t("Capacity")}</dt>
                  <dd>{formatCapacity(result.instrument_detail)}</dd>
                </>
              )}
              {isStaff && (
                <>
                  <dt className="font-medium text-gray-500">{t("Applicant")}</dt>
                  <dd>{result.applicant_name} ({result.applicant_email})</dd>
                </>
              )}
              <dt className="font-medium text-gray-500">{t("Status")}</dt>
              <dd><StatusBadge status={result.status} /></dd>
              <dt className="font-medium text-gray-500">{t("Type")}</dt>
              <dd>{t(result.verification_type_display)}</dd>
              {result.remarks && (
                <>
                  <dt className="font-medium text-gray-500">{t("Remarks")}</dt>
                  <dd>{result.remarks}</dd>
                </>
              )}
              <dt className="font-medium text-gray-500">{t("Submitted")}</dt>
              <dd>{new Date(result.created_at).toLocaleString()}</dd>
              <dt className="font-medium text-gray-500">{t("Last Updated")}</dt>
              <dd>{new Date(result.updated_at).toLocaleString()}</dd>
              {result.assigned_officer_name && (
                <>
                  <dt className="font-medium text-gray-500">{t("Handling Officer")}</dt>
                  <dd>{result.assigned_officer_name}</dd>
                </>
              )}
            </dl>

            {isStaff && (
              <Link to={`/officer/requests/${result.id}`}
                className="mt-4 inline-block text-sm font-medium text-[#1a3a6b] hover:underline">{t("Open in Officer Desk →")}</Link>
            )}

            {!isStaff && (
              <div className="mt-4">
                <WithdrawPanel vr={result} onDone={replaceResult} />
              </div>
            )}

            {!isStaff && (
              <>
                <div className="mt-6 border-t pt-5">
                  <h4 className="mb-3 font-semibold text-gray-800">{t("Verification Fee")}</h4>
                  <FeePanel vr={result} onDone={replaceResult} />
                </div>
                <div className="mt-6 border-t pt-5">
                  <h4 className="mb-1 font-semibold text-gray-800">{t("Documents")}</h4>
                  <p className="mb-3 text-xs text-gray-500">{t("Upload the model approval certificate, purchase invoice and a photo of the instrument so the officer can review your application.")}</p>
                  <DocumentsPanel requestId={result.id} documents={result.documents}
                    canUpload={result.permissions?.upload_documents} onChange={reloadResult} />
                </div>
              </>
            )}

            {result.certificate && (
              <div className="mt-6 rounded-xl border border-green-200 bg-green-50/40 p-5">
                <h4 className="mb-3 font-semibold text-gray-800">{t("Verification Certificate")}</h4>
                <CertificateCard certificate={result.certificate} />
              </div>
            )}

            {result.inspection && (
              <div className="mt-6 border-t pt-5">
                <h4 className="mb-3 font-semibold text-gray-800">{t("Inspection")}</h4>
                <InspectionPanel inspection={result.inspection}
                  unit={result.instrument_detail?.unit} />
              </div>
            )}

            <div className="mt-6 border-t pt-5">
              <h4 className="mb-3 font-semibold text-gray-800">{t("Progress")}</h4>
              <StatusTimeline history={result.history} assignments={result.assignments} />
            </div>
          </div>
        )}

        {/* Requests table */}
        <div className="rounded-2xl border border-gray-100 bg-white p-6 shadow">
          <h3 className="mb-4 text-lg font-semibold text-gray-800">
            {isStaff ? t("All Requests") : t("My Requests")}
          </h3>
          {listLoading ? (
            <div className="flex items-center gap-2 text-gray-400">
              <Loader2 size={18} className="animate-spin" />{" "}{t("Loading…")}</div>
          ) : listError ? (
            <p className="text-sm text-red-600">{listError}</p>
          ) : requests.length === 0 ? (
            <div className="flex flex-col items-center gap-3 py-6 text-center">
              <p className="text-sm text-gray-400">{t("No requests yet.")}</p>
              {!isStaff && (
                <Link to="/submit"
                  className="flex items-center gap-2 rounded-lg bg-[#f4a700] px-5 py-2 text-sm
                             font-bold text-[#1a3a6b] hover:bg-[#e09900]">
                  <FileText size={15} />{" "}{t("Apply for Verification")}</Link>
              )}
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b text-xs uppercase text-gray-400">
                    <th className="pb-2 pr-4">{t("ID")}</th>
                    <th className="pb-2 pr-4">{t("Instrument")}</th>
                    {isStaff && <th className="pb-2 pr-4">{t("Applicant")}</th>}
                    <th className="pb-2 pr-4">{t("Status")}</th>
                    <th className="pb-2">{t("Date")}</th>
                  </tr>
                </thead>
                <tbody>
                  {requests.map((r) => (
                    <tr key={r.id}
                      onClick={() => showRequest(r.id)}
                      className="cursor-pointer border-b last:border-0 hover:bg-gray-50">
                      <td className="py-2 pr-4 font-medium">{r.reference}</td>
                      <td className="py-2 pr-4">{r.instrument_detail?.name}</td>
                      {isStaff && <td className="py-2 pr-4">{r.applicant_name}</td>}
                      <td className="py-2 pr-4"><StatusBadge status={r.status} /></td>
                      <td className="py-2 text-gray-500">
                        {new Date(r.created_at).toLocaleDateString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <Pager page={list.data.page} totalPages={list.data.total_pages} count={list.data.count}
                onPage={setListPage} label="requests" />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
