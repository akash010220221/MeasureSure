import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import {
  BarChart3, Loader2, AlertCircle, Download, Inbox, CheckCircle2, Clock, Award, IndianRupee,
  Table as TableIcon, Users, CalendarClock,
} from "lucide-react";
import api, { downloadFile, parseApiError } from "../../api";
import Loading, { SkeletonRows, SkeletonTiles } from "../../components/ui/Skeleton";

// Chart tokens (light surface). Categorical order validated for colour-blind separation;
// orange/aqua sit below 3:1 contrast, so every chart also has a table view.
const C = {
  series: ["#257de0", "#f47230", "#00b894"],
  grid: "#e7e7e7",
  axis: "#c2c2c2",
  tick: "#666666",
  ink: "#191919",
};
const tick = { fill: C.tick, fontSize: 12 };

const PERIODS = [3, 6, 12, 24];

function Tile({ icon: Icon, label, value, hint }) {
  return (
    <div className="rounded-xl border border-line bg-white p-5 shadow-card">
      <div className="flex items-center gap-2 text-sm text-slate-500">
        <Icon size={16} aria-hidden="true" /> {label}
      </div>
      <p className="mt-2 text-2xl font-bold text-slate-900">{value}</p>
      {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
    </div>
  );
}

function Panel({ title, subtitle, children, table, showTable, onToggle }) {
  return (
    <section className="rounded-xl border border-line bg-white p-6 shadow-card">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h3 className="text-lg font-semibold text-slate-800">{title}</h3>
          {subtitle && <p className="text-xs text-slate-500">{subtitle}</p>}
        </div>
        {table && (
          <button onClick={onToggle}
            className="inline-flex items-center gap-1 rounded-lg border border-line px-2.5 py-1 text-xs text-slate-600 hover:bg-slate-50">
            <TableIcon size={13} /> {showTable ? "Show chart" : "Show table"}
          </button>
        )}
      </div>
      {showTable ? table : children}
    </section>
  );
}

function DataTable({ columns, rows }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr className="border-b text-xs uppercase text-slate-400">
            {columns.map((c) => <th key={c.key} className={`pb-2 pr-4 ${c.num ? "text-right" : ""}`}>{c.label}</th>)}
          </tr>
        </thead>
        <tbody className="tabular-nums">
          {rows.map((r, i) => (
            <tr key={i} className="border-b last:border-0">
              {columns.map((c) => (
                <td key={c.key} className={`py-2 pr-4 ${c.num ? "text-right" : ""}`}>{r[c.key] ?? "—"}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** One-series horizontal bars (no legend: the panel title names the series). */
function HBars({ data, height }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} layout="vertical" margin={{ top: 0, right: 24, bottom: 0, left: 0 }}>
        <CartesianGrid horizontal={false} stroke={C.grid} />
        <XAxis type="number" allowDecimals={false} stroke={C.axis} tick={tick} />
        <YAxis type="category" dataKey="label" width={150} stroke={C.axis} tick={tick} />
        <Tooltip cursor={{ fill: "rgba(26,58,107,0.06)" }} />
        <Bar dataKey="count" name="Requests" fill={C.series[0]} radius={[0, 4, 4, 0]} maxBarSize={20}
          label={{ position: "right", fill: C.ink, fontSize: 12 }} />
      </BarChart>
    </ResponsiveContainer>
  );
}

function ExportBox() {
  const [range, setRange] = useState({ from: "", to: "", status: "" });
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  const run = async (kind) => {
    setBusy(kind);
    setError("");
    const params = new URLSearchParams();
    if (range.from) params.set("from", range.from);
    if (range.to) params.set("to", range.to);
    if (kind === "requests" && range.status) params.set("status", range.status);
    const q = params.toString() ? `?${params}` : "";
    try {
      await downloadFile(`reports/${kind}.csv${q}`, `${kind}-${new Date().toLocaleDateString("en-CA")}.csv`);
    } catch {
      setError("Export failed. Please try again.");
    } finally {
      setBusy("");
    }
  };

  const input = "field-input w-auto";
  return (
    <section className="rounded-xl border border-line bg-white p-6 shadow-card">
      <h3 className="text-lg font-semibold text-slate-800">Export reports</h3>
      <p className="mb-4 text-xs text-slate-500">
        CSV files open directly in Excel. Leave the dates empty to export everything.
      </p>
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <label htmlFor="ex-from" className="mb-1 block text-xs font-medium text-slate-600">From</label>
          <input id="ex-from" type="date" value={range.from} className={input}
            onChange={(e) => setRange({ ...range, from: e.target.value })} />
        </div>
        <div>
          <label htmlFor="ex-to" className="mb-1 block text-xs font-medium text-slate-600">To</label>
          <input id="ex-to" type="date" value={range.to} className={input}
            onChange={(e) => setRange({ ...range, to: e.target.value })} />
        </div>
        <div>
          <label htmlFor="ex-status" className="mb-1 block text-xs font-medium text-slate-600">Requests with status</label>
          <select id="ex-status" value={range.status} className={input}
            onChange={(e) => setRange({ ...range, status: e.target.value })}>
            <option value="">Any status</option>
            <option value="submitted,under_review,inspection_scheduled">Open</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
            <option value="withdrawn">Withdrawn</option>
          </select>
        </div>
        <button onClick={() => run("requests")} disabled={!!busy}
          className="inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-hover disabled:opacity-60">
          {busy === "requests" ? <Loader2 size={15} className="animate-spin" /> : <Download size={15} />} Requests CSV
        </button>
        <button onClick={() => run("certificates")} disabled={!!busy}
          className="inline-flex items-center gap-2 rounded-lg border border-line px-4 py-2 text-sm font-semibold text-ink hover:bg-canvas disabled:opacity-60">
          {busy === "certificates" ? <Loader2 size={15} className="animate-spin" /> : <Download size={15} />} Certificates CSV
        </button>
      </div>
      <p className="mt-2 text-xs text-slate-400">
        Dates filter requests by submission date and certificates by issue date.
      </p>
      {error && <p role="alert" className="mt-2 text-sm text-red-600">{error}</p>}
    </section>
  );
}

export default function AnalyticsPage() {
  const [months, setMonths] = useState(12);
  const [state, setState] = useState({ months: null, data: null, error: "" });
  const [tables, setTables] = useState({});
  const toggle = (k) => setTables((t) => ({ ...t, [k]: !t[k] }));

  useEffect(() => {
    let cancelled = false;
    api.get("reports/summary/", { params: { months } })
      .then(({ data }) => !cancelled && setState({ months, data, error: "" }))
      .catch((err) => !cancelled && setState({ months, data: null, error: parseApiError(err).message }));
    return () => { cancelled = true; };
  }, [months]);

  const loading = state.months !== months;
  const d = state.data;
  const k = d?.kpis;
  const rupees = (v) => `Rs. ${Number(v).toLocaleString("en-IN")}`;

  return (
    <div className="bg-canvas px-4 py-10">
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="flex items-center gap-2 page-title">
              <BarChart3 size={24} /> Analytics
            </h2>
            <p className="text-sm text-slate-500">Verification activity, officer workload and certificates.</p>
          </div>
          <div role="radiogroup" aria-label="Period" className="flex gap-1 rounded-lg border border-line bg-white p-1">
            {PERIODS.map((m) => (
              <button key={m} role="radio" aria-checked={months === m} onClick={() => setMonths(m)}
                className={`rounded-md px-3 py-1.5 text-sm font-medium ${months === m ? "bg-primary text-white" : "text-slate-600 hover:bg-slate-100"}`}>
                {m} months
              </button>
            ))}
          </div>
        </div>

        {state.error && (
          <p role="alert" className="flex items-center gap-2 rounded-lg bg-red-50 p-4 text-sm text-red-700">
            <AlertCircle size={18} /> {state.error}
          </p>
        )}

        {loading && !d ? (
          <Loading label="Loading…"><div className="space-y-6"><SkeletonTiles /><div className="card p-6"><SkeletonRows rows={6} cols={4} /></div></div></Loading>
        ) : d && (
          <div className={`space-y-6 ${loading ? "opacity-60" : ""}`}>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Tile icon={Inbox} label={`Submitted (last ${months} months)`} value={k.submitted}
                hint={`${k.open_now} open now · ${k.unassigned_open} unassigned`} />
              <Tile icon={CheckCircle2} label="Approval rate"
                value={k.approval_rate === null ? "—" : `${k.approval_rate}%`}
                hint={`${k.approved} approved · ${k.rejected} rejected`} />
              <Tile icon={Clock} label="Median days to decision"
                value={k.median_days_to_decision ?? "—"} hint="From submission to approve / reject" />
              <Tile icon={Award} label="Valid certificates" value={k.certificates_valid}
                hint={`${k.certificates_expiring_30d} expiring in 30 days · ${k.certificates_expired} expired`} />
            </div>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Tile icon={IndianRupee} label={`Fees collected (last ${months} months)`} value={rupees(k.fees_collected)} />
              <Tile icon={IndianRupee} label="Fees outstanding on open requests" value={rupees(k.fees_outstanding)}
                hint={`${k.payments_to_confirm} payment(s) waiting for confirmation`} />
            </div>

            <Panel title="Requests per month" subtitle="Submitted by submission date; approved / rejected by decision date"
              showTable={tables.monthly} onToggle={() => toggle("monthly")}
              table={<DataTable rows={d.monthly} columns={[
                { key: "label", label: "Month" }, { key: "submitted", label: "Submitted", num: true },
                { key: "approved", label: "Approved", num: true }, { key: "rejected", label: "Rejected", num: true },
              ]} />}>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={d.monthly} barGap={2} barCategoryGap="25%" margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
                  <CartesianGrid vertical={false} stroke={C.grid} />
                  <XAxis dataKey="label" stroke={C.axis} tick={tick} tickFormatter={(l) => l.split(" ")[0]} />
                  <YAxis allowDecimals={false} stroke={C.axis} tick={tick} />
                  <Tooltip cursor={{ fill: "rgba(26,58,107,0.06)" }} />
                  <Legend wrapperStyle={{ fontSize: 12, color: C.tick }} />
                  <Bar dataKey="submitted" name="Submitted" fill={C.series[0]} radius={[4, 4, 0, 0]} maxBarSize={24} />
                  <Bar dataKey="approved" name="Approved" fill={C.series[1]} radius={[4, 4, 0, 0]} maxBarSize={24} />
                  <Bar dataKey="rejected" name="Rejected" fill={C.series[2]} radius={[4, 4, 0, 0]} maxBarSize={24} />
                </BarChart>
              </ResponsiveContainer>
            </Panel>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <Panel title="Requests by current status" subtitle="All requests, all time"
                showTable={tables.status} onToggle={() => toggle("status")}
                table={<DataTable rows={d.by_status} columns={[{ key: "label", label: "Status" }, { key: "count", label: "Requests", num: true }]} />}>
                <HBars data={d.by_status} height={260} />
              </Panel>
              <Panel title="Requests by instrument category" subtitle={`Submitted in the last ${months} months`}
                showTable={tables.category} onToggle={() => toggle("category")}
                table={<DataTable rows={d.by_category} columns={[{ key: "label", label: "Category" }, { key: "count", label: "Requests", num: true }]} />}>
                <HBars data={d.by_category} height={260} />
              </Panel>
            </div>

            <section className="rounded-xl border border-line bg-white p-6 shadow-card">
              <h3 className="mb-1 flex items-center gap-2 text-lg font-semibold text-slate-800"><Users size={18} /> Officer workload</h3>
              <p className="mb-4 text-xs text-slate-500">Decisions and inspections in the last {months} months; open = assigned now.</p>
              {d.officers.length === 0 ? <p className="text-sm text-slate-400">No active officers.</p> : (
                <DataTable rows={d.officers} columns={[
                  { key: "name", label: "Officer" }, { key: "open_assigned", label: "Open", num: true },
                  { key: "inspections_completed", label: "Inspections", num: true },
                  { key: "approved", label: "Approved", num: true }, { key: "rejected", label: "Rejected", num: true },
                  { key: "median_days_to_decision", label: "Median days", num: true },
                ]} />
              )}
            </section>

            <section className="rounded-xl border border-line bg-white p-6 shadow-card">
              <h3 className="mb-1 flex items-center gap-2 text-lg font-semibold text-slate-800"><CalendarClock size={18} /> Certificates expiring in the next 30 days</h3>
              <p className="mb-4 text-xs text-slate-500">Owners get email reminders automatically; "Re-applied" means a new request is already open.</p>
              {d.expiring_soon.length === 0 ? <p className="text-sm text-slate-400">None in the next 30 days.</p> : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead><tr className="border-b text-xs uppercase text-slate-400">
                      <th className="pb-2 pr-4">Certificate</th><th className="pb-2 pr-4">Instrument</th>
                      <th className="pb-2 pr-4">Owner</th><th className="pb-2 pr-4 text-right">Days left</th><th className="pb-2">Status</th>
                    </tr></thead>
                    <tbody>
                      {d.expiring_soon.map((c) => (
                        <tr key={c.id} className="border-b last:border-0">
                          <td className="py-2 pr-4 font-mono">
                            <Link to={`/officer/requests/${c.request_id}`} className="text-primary hover:underline">{c.certificate_number}</Link>
                          </td>
                          <td className="py-2 pr-4">{c.instrument} <span className="font-mono text-xs text-slate-500">({c.serial_number})</span></td>
                          <td className="py-2 pr-4">{c.owner}</td>
                          <td className="py-2 pr-4 text-right tabular-nums">{c.days_left}</td>
                          <td className="py-2">{c.reapplied
                            ? <span className="text-xs font-medium text-green-700">Re-applied</span>
                            : <span className="text-xs font-medium text-amber-700">Not yet</span>}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            <ExportBox />
          </div>
        )}
      </div>
    </div>
  );
}
