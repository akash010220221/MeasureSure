import { useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle, AlertCircle, Loader2, UserCircle } from "lucide-react";
import api, { parseApiError } from "../api";
import { useAuth } from "../context/AuthContext";
import { STATUS_COLORS, formatStatus } from "../constants/status";

const EMPTY = { instrument_name: "", serial_number: "", manufacturer: "" };

const inputClass = (hasError) =>
  "w-full rounded-lg border px-4 py-2.5 text-gray-800 placeholder:text-gray-400 " +
  "focus:outline-none focus:ring-2 " +
  (hasError
    ? "border-red-400 focus:border-red-500 focus:ring-red-500/20"
    : "border-gray-300 focus:border-[#1a3a6b] focus:ring-[#1a3a6b]/20");

export default function VerificationForm() {
  const { user } = useAuth();
  const [form, setForm] = useState(EMPTY);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [loading, setLoading] = useState(false);

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    if (fieldErrors[e.target.name]) setFieldErrors({ ...fieldErrors, [e.target.name]: "" });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setFieldErrors({});
    setLoading(true);
    try {
      const { data } = await api.post("submit-verification/", form);
      setResult(data);
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setError(message);
      setFieldErrors(fields);
    } finally {
      setLoading(false);
    }
  };

  const field = (name, label, { required, placeholder }) => (
    <div>
      <label htmlFor={name} className="mb-1.5 block text-sm font-medium text-gray-700">
        {label} {required && <span className="text-red-500">*</span>}
      </label>
      <input id={name} name={name} value={form[name]} onChange={handleChange}
        required={required} placeholder={placeholder}
        className={inputClass(fieldErrors[name])} />
      {fieldErrors[name] && <p className="mt-1 text-xs text-red-600">{fieldErrors[name]}</p>}
    </div>
  );

  return (
    <div className="bg-gray-50 px-4 py-10">
      <div className="mx-auto max-w-2xl">
        <h2 className="mb-1 text-2xl font-bold text-[#1a3a6b]">Apply for Verification</h2>
        <p className="mb-8 text-sm text-gray-500">
          Submit your weighing or measuring instrument for verification.
        </p>

        {/* ── Success result ── */}
        {result && (
          <div className="rounded-2xl border border-green-200 bg-white p-6 shadow">
            <div className="mb-4 flex items-center gap-2 text-green-700">
              <CheckCircle size={24} />
              <h3 className="text-lg font-semibold">Request Submitted!</h3>
            </div>
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
              <dt className="font-medium text-gray-500">Request ID</dt>
              <dd className="text-gray-800">VR-{result.id}</dd>
              <dt className="font-medium text-gray-500">Instrument</dt>
              <dd className="text-gray-800">{result.instrument_detail?.name}</dd>
              <dt className="font-medium text-gray-500">Serial Number</dt>
              <dd className="text-gray-800">{result.instrument_detail?.serial_number}</dd>
              <dt className="font-medium text-gray-500">Status</dt>
              <dd>
                <span className={`inline-block rounded-full px-3 py-0.5 text-xs font-semibold ${STATUS_COLORS[result.status] || ""}`}>
                  {formatStatus(result.status)}
                </span>
              </dd>
              <dt className="font-medium text-gray-500">Submitted</dt>
              <dd className="text-gray-800">{new Date(result.created_at).toLocaleString()}</dd>
            </dl>

            <div className="mt-6 flex flex-wrap gap-3">
              <button
                onClick={() => { setResult(null); setForm(EMPTY); }}
                className="rounded-lg bg-[#1a3a6b] px-5 py-2 text-sm font-medium text-white
                           hover:bg-[#152f58]">
                Submit Another
              </button>
              <Link to="/track"
                className="rounded-lg border border-[#1a3a6b] px-5 py-2 text-sm font-medium
                           text-[#1a3a6b] hover:bg-[#1a3a6b]/5">
                View My Requests
              </Link>
            </div>
          </div>
        )}

        {/* ── Form ── */}
        {!result && (
          <form onSubmit={handleSubmit}
            className="space-y-6 rounded-2xl border border-gray-100 bg-white p-8 shadow-lg">
            {error && (
              <div role="alert"
                className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
                <AlertCircle size={18} className="mt-0.5 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {/* Applicant (from account) */}
            <div className="flex items-center gap-3 rounded-lg bg-[#1a3a6b]/5 p-4">
              <UserCircle size={32} className="text-[#1a3a6b]" />
              <div className="text-sm">
                <p className="font-semibold text-gray-800">
                  {[user.first_name, user.last_name].filter(Boolean).join(" ") || user.username}
                </p>
                <p className="text-gray-500">{user.email}</p>
              </div>
              <span className="ml-auto text-xs text-gray-400">Applicant</span>
            </div>

            <fieldset className="space-y-4">
              <legend className="mb-2 text-sm font-semibold uppercase tracking-wide text-gray-400">
                Instrument Details
              </legend>
              {field("instrument_name", "Instrument Name",
                { required: true, placeholder: "e.g. Electronic Weighing Scale" })}
              {field("serial_number", "Serial Number",
                { required: true, placeholder: "e.g. SN-2024-00123" })}
              {field("manufacturer", "Manufacturer",
                { placeholder: "e.g. Mettler Toledo" })}
            </fieldset>

            <button type="submit" disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-lg
                         bg-[#f4a700] px-6 py-3 font-bold text-[#1a3a6b]
                         hover:bg-[#e09900] disabled:opacity-60">
              {loading && <Loader2 size={18} className="animate-spin" />}
              {loading ? "Submitting…" : "Submit Verification Request"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
