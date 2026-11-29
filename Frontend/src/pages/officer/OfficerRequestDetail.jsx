import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  ArrowLeft, Loader2, AlertCircle, Search, CalendarClock, CheckCircle2, XCircle, Lock,
} from "lucide-react";
import api, { parseApiError } from "../../api";
import StatusBadge from "../../components/StatusBadge";
import StatusTimeline from "../../components/StatusTimeline";
import InspectionPanel from "../../components/InspectionPanel";
import AssignmentPanel from "../../components/AssignmentPanel";
import CertificateCard from "../../components/CertificateCard";
import DocumentsPanel from "../../components/DocumentsPanel";
import FeePanel from "../../components/FeePanel";
import { useAuth } from "../../context/AuthContext";
import { formatCapacity } from "../../constants/instrument";
import Loading, { SkeletonRows, SkeletonText } from "../../components/ui/Skeleton";

const ACTIONS = {
  under_review:         { label: "Start Review",        icon: Search,        cls: "bg-primary hover:bg-primary-hover text-white" },
  inspection_scheduled: { label: "Schedule Inspection", icon: CalendarClock, cls: "bg-purple-700 hover:bg-purple-800 text-white" },
  approved:             { label: "Approve",             icon: CheckCircle2,  cls: "bg-green-700 hover:bg-green-800 text-white" },
  rejected:             { label: "Reject",              icon: XCircle,       cls: "bg-white border border-red-300 text-red-700 hover:bg-red-50" },
};

const inputCls = "field-input";

// <input type="datetime-local"> wants local time without seconds/zone
function toLocalInput(date) {
  const d = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
  return d.toISOString().slice(0, 16);
}

// Default slot offered when scheduling: tomorrow, 10:00 local time
function tomorrowAt10() {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  d.setHours(10, 0, 0, 0);
  return d;
}

const VERIFICATION_TYPES = [
  { value: "initial",    label: "Initial verification" },
  { value: "subsequent", label: "Re-verification" },
  { value: "in_service", label: "In-service inspection (2× MPE)" },
];

/** Officer can change the verification type until the first reading is recorded. */
function VerificationTypeControl({ vr, onDone }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const editable = vr.permissions?.set_verification_type;

  const change = async (e) => {
    const value = e.target.value;
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post(`verification-requests/${vr.id}/verification-type/`,
        { verification_type: value });
      onDone(data);
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setError(fields.verification_type || message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-wrap items-center gap-3 border-t pt-4 text-sm">
      <label htmlFor="vtype" className="font-medium text-slate-700">Verification type:</label>
      {editable ? (
        <select id="vtype" value={vr.verification_type} onChange={change} disabled={busy}
          className="rounded-lg border border-line bg-white px-3 py-1.5 text-sm focus:border-primary focus:outline-none">
          {VERIFICATION_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
        </select>
      ) : (
        <span id="vtype" className="font-semibold text-slate-900">{vr.verification_type_display}</span>
      )}
      {busy && <Loader2 size={15} className="animate-spin text-slate-400" />}
      {editable && <span className="text-xs text-slate-500">Can be changed until the first reading is recorded.</span>}
      {error && <span role="alert" className="text-xs text-red-600">{error}</span>}
    </div>
  );
}

function Card({ title, children }) {
  return (
    <section className="rounded-xl border border-line bg-white p-6 shadow-card">
      <h3 className="mb-4 text-lg font-semibold text-slate-800">{title}</h3>
      {children}
    </section>
  );
}

function Detail({ label, children }) {
  return (
    <>
      <dt className="font-medium text-slate-500">{label}</dt>
      <dd className="text-slate-800">{children || "—"}</dd>
    </>
  );
}

function ActionPanel({ vr, onDone }) {
  const [action, setAction] = useState(null);
  const [remarks, setRemarks] = useState("");
  const [scheduledAt, setScheduledAt] = useState("");
  const [location, setLocation] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});

  const inspection = vr.inspection;
  const feeCleared = ["not_required", "paid", "waived"].includes(vr.fee_status);
  const approvalBlocked =
    !inspection || inspection.status !== "completed" || inspection.result !== "pass";

  const choose = (to) => {
    setAction(to);
    setError("");
    setFieldErrors({});
    if (to === "inspection_scheduled") {
      setScheduledAt(toLocalInput(tomorrowAt10()));
      setLocation(vr.instrument_detail?.location || "");
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    setFieldErrors({});
    const body = { to_status: action, remarks };
    if (action === "inspection_scheduled") {
      body.scheduled_at = new Date(scheduledAt).toISOString();
      body.location = location;
    }
    try {
      const { data } = await api.post(`verification-requests/${vr.id}/transition/`, body);
      setAction(null);
      setRemarks("");
      onDone(data);
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setError(fields.to_status || message);
      setFieldErrors(fields);
    } finally {
      setBusy(false);
    }
  };

  if (vr.allowed_transitions.length === 0) {
    const closed = vr.status === "approved" || vr.status === "rejected";
    return (
      <p className="flex items-center gap-2 text-sm text-slate-500">
        <Lock size={16} aria-hidden="true" />
        {closed
          ? "This request is closed. No further actions are possible."
          : `Assigned to ${vr.assigned_officer_name}. Only they or an administrator can act on it.`}
      </p>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        {vr.allowed_transitions.map((to) => {
          const { label, icon: Icon, cls } = ACTIONS[to];
          const feeBlocked = to === "inspection_scheduled" && !feeCleared;
          const disabled = (to === "approved" && approvalBlocked) || feeBlocked;
          return (
            <button key={to} onClick={() => choose(to)} disabled={disabled}
              title={feeBlocked ? "Confirm or waive the fee first"
                : disabled ? "Complete the inspection with a PASS result first" : undefined}
              className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold
                          disabled:cursor-not-allowed disabled:opacity-40 ${cls}
                          ${action === to ? "ring-2 ring-offset-2 ring-primary" : ""}`}>
              <Icon size={16} aria-hidden="true" /> {label}
            </button>
          );
        })}
      </div>
      {vr.allowed_transitions.includes("inspection_scheduled") && !feeCleared && (
        <p className="text-xs text-amber-800">
          Schedule Inspection unlocks once the fee (Rs. {vr.fee_amount}) is confirmed or waived —
          see the Fee section below.
        </p>
      )}
      {vr.allowed_transitions.includes("approved") && approvalBlocked && (
        <p className="text-xs text-slate-500">
          Approve unlocks once the inspection is completed with a PASS result.
        </p>
      )}

      {action && (
        <form onSubmit={submit} className="space-y-3 rounded-xl bg-slate-50 p-4">
          <p className="text-sm font-semibold text-slate-800">{ACTIONS[action].label}</p>

          {action === "inspection_scheduled" && (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              <div>
                <label htmlFor="sched-at" className="mb-1 block text-xs font-medium text-slate-600">
                  Date &amp; time <span className="text-red-500">*</span>
                </label>
                <input id="sched-at" type="datetime-local" required value={scheduledAt}
                  onChange={(e) => setScheduledAt(e.target.value)} className={inputCls} />
                {fieldErrors.scheduled_at && <p className="mt-1 text-xs text-red-600">{fieldErrors.scheduled_at}</p>}
              </div>
              <div>
                <label htmlFor="sched-loc" className="mb-1 block text-xs font-medium text-slate-600">Location</label>
                <input id="sched-loc" value={location} onChange={(e) => setLocation(e.target.value)}
                  placeholder="Inspection address" className={inputCls} />
              </div>
            </div>
          )}

          <div>
            <label htmlFor="remarks" className="mb-1 block text-xs font-medium text-slate-600">
              Remarks for the applicant {action === "rejected" && <span className="text-red-500">*</span>}
            </label>
            <textarea id="remarks" rows={3} value={remarks} required={action === "rejected"}
              onChange={(e) => setRemarks(e.target.value)}
              placeholder={action === "rejected" ? "Reason for rejection" : "Optional"}
              className={inputCls} />
            {fieldErrors.remarks && <p className="mt-1 text-xs text-red-600">{fieldErrors.remarks}</p>}
          </div>

          {error && (
            <div role="alert" className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
              <AlertCircle size={18} className="mt-0.5 shrink-0" /> <span>{error}</span>
            </div>
          )}

          <div className="flex gap-2">
            <button type="submit" disabled={busy}
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-2 text-sm
                         font-semibold text-white hover:bg-primary-hover disabled:opacity-60">
              {busy && <Loader2 size={15} className="animate-spin" />} Confirm
            </button>
            <button type="button" onClick={() => setAction(null)}
              className="rounded-lg px-4 py-2 text-sm text-slate-600 hover:bg-slate-200">
              Cancel
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

export default function OfficerRequestDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const [state, setState] = useState({ id: null, vr: null, error: "" });

  const fetchRequest = useCallback(
    () => api.get(`verification-requests/${encodeURIComponent(id)}/`).then(({ data }) => data),
    [id]
  );

  useEffect(() => {
    let cancelled = false;
    fetchRequest()
      .then((vr) => !cancelled && setState({ id, vr, error: "" }))
      .catch((err) => !cancelled && setState({
        id, vr: null,
        error: err.response?.status === 404 ? "Request not found." : parseApiError(err).message,
      }));
    return () => { cancelled = true; };
  }, [id, fetchRequest]);

  const reload = () => fetchRequest().then((vr) => setState({ id, vr, error: "" }));

  if (state.id !== id) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6"><Loading label="Loading request…"><div className="space-y-6"><SkeletonText className="h-8 w-48" /><div className="grid gap-6 lg:grid-cols-3"><div className="card space-y-4 p-6 lg:col-span-2"><SkeletonRows rows={6} cols={3} /></div><div className="card p-6"><SkeletonRows rows={4} cols={2} /></div></div></div></Loading></div>
    );
  }

  const { vr, error } = state;
  const back = (
    <Link to="/officer" className="inline-flex items-center gap-1 text-sm text-primary hover:underline">
      <ArrowLeft size={16} /> Back to Officer Desk
    </Link>
  );

  if (error) {
    return (
      <div className="mx-auto max-w-5xl space-y-4 px-4 py-10">
        {back}
        <p role="alert" className="rounded-lg bg-red-50 p-4 text-sm text-red-700">{error}</p>
      </div>
    );
  }

  const inst = vr.instrument_detail;
  const canEditInspection = vr.allowed_transitions.length > 0;
  const update = (data) => setState({ id, vr: data, error: "" });

  return (
    <div className="bg-canvas px-4 py-10">
      <div className="mx-auto max-w-5xl space-y-6">
        {back}

        <div className="flex flex-wrap items-center gap-3">
          <h2 className="page-title">{vr.reference}</h2>
          <StatusBadge status={vr.status} />
          <span className="text-sm text-slate-500">
            Assigned to: {vr.assigned_officer_name || "Unassigned"}
          </span>
        </div>

        <Card title="Actions">
          <div className="space-y-5">
            <ActionPanel vr={vr} onDone={update} />
            <VerificationTypeControl vr={vr} onDone={update} />
          </div>
        </Card>

        {vr.can_assign && (
          <Card title="Assignment">
            {/* key resets the dropdown whenever the assignment changes */}
            <AssignmentPanel key={vr.assigned_officer ?? "none"} vr={vr}
              onDone={(data) => setState({ id, vr: data, error: "" })} />
          </Card>
        )}

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card title="Instrument">
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
              <Detail label="Name">{inst.name}</Detail>
              <Detail label="Category">{inst.category_display}</Detail>
              <Detail label="Serial Number"><span className="font-mono">{inst.serial_number}</span></Detail>
              <Detail label="Manufacturer">{inst.manufacturer}</Detail>
              <Detail label="Model">{inst.model_number}</Detail>
              <Detail label="Accuracy Class">{inst.accuracy_class && inst.accuracy_class_display}</Detail>
              <Detail label="Capacity">{formatCapacity(inst)}</Detail>
              <Detail label="Place of Use">{inst.location}</Detail>
            </dl>
          </Card>
          <Card title="Applicant">
            <dl className="grid grid-cols-2 gap-x-4 gap-y-2 text-sm">
              <Detail label="Name">{vr.applicant_name}</Detail>
              <Detail label="Email">{vr.applicant_email}</Detail>
              <Detail label="Submitted">{new Date(vr.created_at).toLocaleString()}</Detail>
              <Detail label="Last Updated">{new Date(vr.updated_at).toLocaleString()}</Detail>
            </dl>
          </Card>
        </div>

        {vr.certificate && (
          <Card title="Certificate">
            <CertificateCard certificate={vr.certificate} canRevoke={user.role === "admin"}
              onChange={reload} />
          </Card>
        )}

        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <Card title="Fee">
            <FeePanel vr={vr} onDone={update} />
          </Card>
          <Card title={`Documents (${vr.documents.length})`}>
            <DocumentsPanel requestId={vr.id} documents={vr.documents} isStaff
              canUpload={vr.permissions?.upload_documents} onChange={reload} />
          </Card>
        </div>

        {vr.inspection && (
          <Card title="Inspection">
            <InspectionPanel inspection={vr.inspection} unit={inst.unit}
              editable={canEditInspection} canReschedule={vr.permissions?.reschedule}
              onChange={reload} />
          </Card>
        )}

        <Card title="History">
          <StatusTimeline history={vr.history} assignments={vr.assignments} />
        </Card>
      </div>
    </div>
  );
}
