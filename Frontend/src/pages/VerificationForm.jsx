import { useState } from "react";
import { Link } from "react-router-dom";
import { CheckCircle, AlertCircle, Loader2, UserCircle } from "lucide-react";
import api, { parseApiError } from "../api";
import { useAuth } from "../context/AuthContext";
import { STATUS_COLORS, formatStatus } from "../constants/status";
import { CATEGORIES, ACCURACY_CLASSES, UNITS, hasAccuracyClass } from "../constants/instrument";

const EMPTY = {
  name: "", category: "weighing", manufacturer: "", model_number: "", serial_number: "",
  accuracy_class: "", max_capacity: "", min_capacity: "", scale_interval: "", unit: "",
  location: "",
};

const inputClass = (hasError) =>
  "w-full rounded-lg border bg-white px-4 py-2.5 text-gray-800 placeholder:text-gray-400 " +
  "focus:outline-none focus:ring-2 " +
  (hasError
    ? "border-red-400 focus:border-red-500 focus:ring-red-500/20"
    : "border-gray-300 focus:border-[#1a3a6b] focus:ring-[#1a3a6b]/20");

function Label({ name, children, required }) {
  return (
    <label htmlFor={name} className="mb-1.5 block text-sm font-medium text-gray-700">
      {children} {required && <span className="text-red-500">*</span>}
    </label>
  );
}

function FieldError({ message }) {
  return message ? <p className="mt-1 text-xs text-red-600">{message}</p> : null;
}

// Send only filled-in fields; the API treats missing optional fields as blank/null
function toPayload(form) {
  const payload = {};
  for (const [key, value] of Object.entries(form)) {
    const v = typeof value === "string" ? value.trim() : value;
    if (v !== "") payload[key] = v;
  }
  if (!hasAccuracyClass(payload.category)) delete payload.accuracy_class;
  return payload;
}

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
      const { data } = await api.post("submit-verification/", toPayload(form));
      setResult(data);
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setError(message);
      setFieldErrors(fields);
    } finally {
      setLoading(false);
    }
  };

  const textField = (name, label, { required, placeholder, ...rest } = {}) => (
    <div>
      <Label name={name} required={required}>{label}</Label>
      <input id={name} name={name} value={form[name]} onChange={handleChange}
        required={required} placeholder={placeholder}
        className={inputClass(fieldErrors[name])} {...rest} />
      <FieldError message={fieldErrors[name]} />
    </div>
  );

  const selectField = (name, label, options, { required, placeholder } = {}) => (
    <div>
      <Label name={name} required={required}>{label}</Label>
      <select id={name} name={name} value={form[name]} onChange={handleChange}
        required={required} className={inputClass(fieldErrors[name])}>
        {placeholder && <option value="">{placeholder}</option>}
        {options.map((o) => (
          <option key={o.value ?? o} value={o.value ?? o}>{o.label ?? o}</option>
        ))}
      </select>
      <FieldError message={fieldErrors[name]} />
    </div>
  );

  const numberField = (name, label, placeholder) =>
    textField(name, label, { type: "number", step: "any", min: "0", placeholder, inputMode: "decimal" });

  return (
    <div className="bg-gray-50 px-4 py-10">
      <div className="mx-auto max-w-3xl">
        <h2 className="mb-1 text-2xl font-bold text-[#1a3a6b]">Apply for Verification</h2>
        <p className="mb-8 text-sm text-gray-500">
          Submit your weighing or measuring instrument for verification. If the instrument
          is already registered to your account, enter the same serial number to request
          re-verification.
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
              <dd className="text-gray-800">{result.reference}</dd>
              <dt className="font-medium text-gray-500">Instrument</dt>
              <dd className="text-gray-800">
                {result.instrument_detail?.name} ({result.instrument_detail?.category_display})
              </dd>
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
            className="space-y-8 rounded-2xl border border-gray-100 bg-white p-6 shadow-lg sm:p-8">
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
                Instrument Identity
              </legend>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                {textField("name", "Instrument Name",
                  { required: true, placeholder: "e.g. Electronic Platform Scale" })}
                {selectField("category", "Category", CATEGORIES, { required: true })}
                {textField("serial_number", "Serial Number",
                  { required: true, placeholder: "e.g. SN-2024-00123" })}
                {textField("manufacturer", "Manufacturer", { placeholder: "e.g. Mettler Toledo" })}
                {textField("model_number", "Model Number", { placeholder: "e.g. PS-150" })}
                {textField("location", "Place of Use", { placeholder: "Shop / premises address" })}
              </div>
            </fieldset>

            <fieldset className="space-y-4">
              <legend className="mb-2 text-sm font-semibold uppercase tracking-wide text-gray-400">
                Metrological Characteristics
              </legend>
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                {hasAccuracyClass(form.category) &&
                  selectField("accuracy_class", "Accuracy Class", ACCURACY_CLASSES,
                    { placeholder: "Select class" })}
                {selectField("unit", "Unit", UNITS, { placeholder: "Select unit" })}
                {numberField("max_capacity", "Max Capacity (Max)", "e.g. 150")}
                {numberField("min_capacity", "Min Capacity (Min)", "e.g. 0.4")}
                {numberField("scale_interval", "Verification Scale Interval (e)", "e.g. 0.02")}
              </div>
              <p className="text-xs text-gray-400">
                Find these on the instrument's data plate. Max, Min and e use the selected unit.
              </p>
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
