import { BadgeCheck, CheckCircle2, Clock, ScanLine } from "lucide-react";
import { useT } from "../../i18n";
import { LogoMark } from "../ui/Logo";

/** Cells of a decorative QR-like pattern, generated once (fixed seed). */
const QR_CELLS = (() => {
  const n = 21;
  let seed = 7;
  const rnd = () => ((seed = (seed * 9301 + 49297) % 233280) / 233280);
  const finder = (x, y) => [[0, 0], [n - 7, 0], [0, n - 7]].some(([fx, fy]) => x >= fx && x < fx + 7 && y >= fy && y < fy + 7);
  const out = [];
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      if (!finder(x, y) && rnd() > 0.52) out.push([x, y]);
    }
  }
  return out;
})();

function QrPattern({ size = 92 }) {
  const cells = QR_CELLS;
  const finderAt = (x, y) => (
    <g key={`${x}-${y}`}>
      <rect x={x} y={y} width="7" height="7" rx="1.2" fill="#0f172a" />
      <rect x={x + 1} y={y + 1} width="5" height="5" rx="0.8" fill="#fff" />
      <rect x={x + 2} y={y + 2} width="3" height="3" rx="0.6" fill="#0f172a" />
    </g>
  );
  return (
    <svg width={size} height={size} viewBox="0 0 21 21" aria-hidden="true">
      {cells.map(([x, y]) => <rect key={`${x}.${y}`} x={x + 0.08} y={y + 0.08} width="0.84" height="0.84" rx="0.15" fill="#0f172a" />)}
      {finderAt(0, 0)}{finderAt(14, 0)}{finderAt(0, 14)}
    </svg>
  );
}

/**
 * Hero illustration: a certificate with QR, an inspection reading checked
 * against the MPE, and a status update — the three things the product does.
 * Purely decorative (aria-hidden); the values are illustrative.
 */
export default function HeroVisual() {
  const { t } = useT();
  return (
    <div className="relative mx-auto w-full max-w-[30rem] select-none" aria-hidden="true">
      {/* soft halo */}
      <div className="absolute -inset-8 rounded-[2rem] bg-[radial-gradient(closest-side,rgba(37,99,235,0.12),transparent)]" />

      {/* certificate card */}
      <div className="relative rounded-2xl border border-line bg-surface p-6 shadow-pop">
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-3">
            <LogoMark size={40} />
            <div>
              <p className="text-[0.7rem] font-semibold uppercase tracking-[0.14em] text-muted">{t("Certificate of Verification")}</p>
              <p className="mt-0.5 font-mono text-sm font-semibold text-ink">MS-2026-000128</p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold text-success ring-1 ring-emerald-200">
            <BadgeCheck size={14} /> {t("Valid")}
          </span>
        </div>

        <div className="mt-6 grid grid-cols-[1fr_auto] gap-6">
          <dl className="space-y-3 text-sm">
            {[
              [t("Instrument"), t("Electronic Platform Scale")],
              [t("Accuracy class"), "Class III"],
              [t("Capacity"), "Max 150 kg · e = 20 g"],
              [t("Seal / stamp no."), "LM/2026/0042"],
            ].map(([k, v]) => (
              <div key={k}>
                <dt className="text-xs text-muted">{k}</dt>
                <dd className="font-medium text-ink">{v}</dd>
              </div>
            ))}
          </dl>
          <div className="flex flex-col items-center gap-2">
            <div className="rounded-xl border border-line bg-white p-2.5"><QrPattern /></div>
            <span className="inline-flex items-center gap-1 text-[0.7rem] font-medium text-muted"><ScanLine size={12} /> {t("Scan to verify")}</span>
          </div>
        </div>

        <div className="mt-6 h-px bg-gradient-to-r from-transparent via-line to-transparent" />
        <div className="mt-4 flex items-center justify-between text-xs text-muted">
          <span>{t("Valid until")} <span className="font-medium text-ink">29 Nov 2027</span></span>
          <span className="font-display text-sm font-semibold italic text-accent">Verified</span>
        </div>
      </div>

      {/* reading card */}
      <div className="absolute -left-2 -bottom-10 w-56 animate-float rounded-xl border border-line bg-surface p-4 shadow-raised sm:-left-12">
        <p className="text-[0.7rem] font-semibold uppercase tracking-[0.12em] text-muted">{t("Test reading")}</p>
        <div className="mt-2 flex items-baseline gap-1.5">
          <span className="font-mono text-2xl font-semibold tabular-nums text-ink">10.01</span>
          <span className="text-sm text-muted">kg</span>
        </div>
        <div className="mt-1 text-xs text-muted">{t("Reference")} 10.000 kg · MPE ±0.010</div>
        <div className="mt-3 inline-flex items-center gap-1 rounded-md bg-emerald-50 px-2 py-1 text-xs font-semibold text-success">
          <CheckCircle2 size={13} /> {t("Within MPE")}
        </div>
      </div>

      {/* status chip */}
      <div className="absolute -right-3 -top-6 flex animate-float items-center gap-2.5 rounded-full border border-line bg-surface py-2 pl-2 pr-4 shadow-raised [animation-delay:1.5s] sm:-right-8">
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-primary-soft text-primary"><Clock size={16} /></span>
        <div className="leading-tight">
          <p className="text-xs font-semibold text-ink">VR-1024</p>
          <p className="text-[0.7rem] text-muted">{t("Inspection Scheduled")}</p>
        </div>
      </div>
    </div>
  );
}
