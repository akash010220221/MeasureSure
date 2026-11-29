import { useRef, useState } from "react";
import { FileText, Image as ImageIcon, Download, Trash2, Upload, Loader2, AlertCircle } from "lucide-react";
import api, { downloadFile, parseApiError } from "../api";
import { DOC_TYPES } from "../constants/documents";
import { useT } from "../i18n";

const MAX_MB = 5;
const ACCEPT = ".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png";

const kb = (bytes) => (bytes >= 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.ceil(bytes / 1024)} KB`);

/**
 * Documents attached to a request. `documents` comes from the request detail API;
 * `canUpload` from its permissions. `onChange` reloads the request after a change.
 */
export default function DocumentsPanel({ requestId, documents = [], canUpload = false, onChange, isStaff = false }) {
  const { t } = useT();
  const [docType, setDocType] = useState(isStaff ? "inspection" : "model_approval");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const fileRef = useRef(null);

  const upload = async (e) => {
    e.preventDefault();
    const file = fileRef.current?.files?.[0];
    if (!file) return;
    if (file.size > MAX_MB * 1024 * 1024) {
      setError(t("The file is larger than {n} MB.", { n: MAX_MB }));
      return;
    }
    setBusy(true);
    setError("");
    try {
      const body = new FormData();
      body.append("doc_type", docType);
      body.append("file", file);
      await api.post(`verification-requests/${requestId}/documents/`, body);
      fileRef.current.value = "";
      await onChange?.();
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setError(fields.file || message);
    } finally {
      setBusy(false);
    }
  };

  const remove = async (doc) => {
    setBusy(true);
    setError("");
    try {
      await api.delete(`documents/${doc.id}/`);
      await onChange?.();
    } catch (err) {
      setError(parseApiError(err).message);
    } finally {
      setBusy(false);
    }
  };

  const download = async (doc) => {
    setError("");
    try {
      await downloadFile(`documents/${doc.id}/download/`, doc.original_name);
    } catch {
      setError(t("Download failed. Please try again."));
    }
  };

  return (
    <div className="space-y-4">
      {documents.length === 0 ? (
        <p className="text-sm text-gray-400">{t("No documents uploaded yet.")}</p>
      ) : (
        <ul className="divide-y rounded-xl border border-gray-100">
          {documents.map((d) => {
            const Icon = d.content_type.startsWith("image/") ? ImageIcon : FileText;
            return (
              <li key={d.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
                <Icon size={20} className="shrink-0 text-[#1a3a6b]" aria-hidden="true" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-gray-800" title={d.original_name}>
                    {d.original_name}
                  </p>
                  <p className="text-xs text-gray-500">
                    {t(d.doc_type_display)} · {kb(d.size)} · {d.uploaded_by_name}
                    {d.uploaded_by_role !== "applicant" && ` (${d.uploaded_by_role})`} ·{" "}
                    {new Date(d.uploaded_at).toLocaleDateString()}
                  </p>
                </div>
                <button onClick={() => download(d)} aria-label={`Download ${d.original_name}`}
                  className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-sm text-[#1a3a6b] hover:bg-[#1a3a6b]/5">
                  <Download size={15} />{" "}{t("Download")}</button>
                {d.can_delete && (
                  <button onClick={() => remove(d)} disabled={busy} aria-label={`Delete ${d.original_name}`}
                    className="rounded-lg p-1.5 text-gray-400 hover:bg-red-50 hover:text-red-600 disabled:opacity-50">
                    <Trash2 size={15} />
                  </button>
                )}
              </li>
            );
          })}
        </ul>
      )}

      {canUpload && (
        <form onSubmit={upload} className="grid grid-cols-1 items-end gap-3 rounded-xl bg-gray-50 p-4 sm:grid-cols-[14rem_1fr_auto]">
          <div>
            <label htmlFor={`doc-type-${requestId}`} className="mb-1 block text-xs font-medium text-gray-600">{t("Document type")}</label>
            <select id={`doc-type-${requestId}`} value={docType} onChange={(e) => setDocType(e.target.value)}
              className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm focus:border-[#1a3a6b] focus:outline-none">
              {DOC_TYPES.map((opt) => <option key={opt.value} value={opt.value}>{t(opt.label)}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor={`doc-file-${requestId}`} className="mb-1 block text-xs font-medium text-gray-600">{t("File (PDF, JPG or PNG, up to")}{" "}{MAX_MB}{" "}{t("MB)")}</label>
            <input id={`doc-file-${requestId}`} ref={fileRef} type="file" accept={ACCEPT} required
              className="block w-full text-sm text-gray-700 file:mr-3 file:rounded-lg file:border-0 file:bg-[#1a3a6b]/10 file:px-3 file:py-2 file:text-sm file:font-medium file:text-[#1a3a6b]" />
          </div>
          <button type="submit" disabled={busy}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-[#1a3a6b] px-4 py-2 text-sm font-semibold text-white hover:bg-[#152f58] disabled:opacity-60">
            {busy ? <Loader2 size={15} className="animate-spin" /> : <Upload size={15} />}{" "}{t("Upload")}</button>
        </form>
      )}

      {error && (
        <p role="alert" className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
          <AlertCircle size={16} className="mt-0.5 shrink-0" /> {error}
        </p>
      )}
    </div>
  );
}
