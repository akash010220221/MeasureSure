import { ShieldCheck, Gauge, Mail, QrCode } from "lucide-react";
import { msg, useT } from "../../i18n";
import { LogoMark } from "../ui/Logo";

const POINTS = [
  { icon: Mail, text: msg("Email updates at every step") },
  { icon: Gauge, text: msg("MPE checked automatically") },
  { icon: QrCode, text: msg("QR-verifiable certificates") },
  { icon: ShieldCheck, text: msg("Your documents stay private to you and the officers") },
];

/**
 * Split layout for sign-in style pages: the form on the left, a quiet brand
 * panel on the right (large screens only).
 */
export function AuthShell({ icon: Icon, title, subtitle, wide = false, footnote, children }) {
  const { t } = useT();
  return (
    <div className="grid min-h-[calc(100vh-4rem)] lg:grid-cols-[1fr_minmax(0,30rem)] xl:grid-cols-[1fr_minmax(0,36rem)]">
      <div className="flex items-center justify-center px-4 py-12 sm:px-8">
        <div className={`w-full ${wide ? "max-w-xl" : "max-w-md"}`}>
          <div className="mb-7">
            {Icon && (
              <span className="mb-5 flex h-11 w-11 items-center justify-center rounded-xl border border-line bg-surface text-primary shadow-xs">
                <Icon size={20} aria-hidden="true" />
              </span>
            )}
            <h1 className="text-2xl font-bold tracking-tight text-ink sm:text-[1.7rem]">{title}</h1>
            {subtitle && <p className="mt-1.5 text-sm text-muted">{subtitle}</p>}
          </div>
          <div className="card animate-fade-up p-6 sm:p-8">{children}</div>
          {footnote && <p className="mt-5 text-center text-xs text-subtle">{footnote}</p>}
        </div>
      </div>

      <aside className="relative hidden overflow-hidden bg-ink lg:block" aria-hidden="true">
        <div className="bg-grid-dark absolute inset-0 [mask-image:radial-gradient(ellipse_at_top_left,black,transparent_75%)]" />
        <div className="absolute -bottom-32 -right-32 h-96 w-96 rounded-full bg-[radial-gradient(closest-side,rgba(212,168,83,0.22),transparent)]" />
        <div className="relative flex h-full flex-col justify-between p-12">
          <LogoMark size={44} />
          <div>
            <p className="font-display text-3xl font-bold leading-tight tracking-tight text-white">
              {t("Precision verified.")}<br />
              <span className="text-accent">{t("Trust delivered.")}</span>
            </p>
            <ul className="mt-8 space-y-4">
              {POINTS.map(({ icon: PIcon, text }) => (
                <li key={text} className="flex items-center gap-3 text-sm text-slate-300">
                  <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-white/5 text-accent ring-1 ring-white/10">
                    <PIcon size={16} />
                  </span>
                  {t(text)}
                </li>
              ))}
            </ul>
          </div>
          <p className="text-xs text-slate-500">MeasureSure · {t("Legal Metrology · Online Verification")}</p>
        </div>
      </aside>
    </div>
  );
}

/** Shared frame for the small auth pages (forgot / reset password, verify email). */
export default function AuthCard({ icon, title, subtitle, children }) {
  const { t } = useT();
  return <AuthShell icon={icon} title={t(title)} subtitle={subtitle}>{children}</AuthShell>;
}

export function Alert({ kind = "error", children }) {
  const cls = kind === "success"
    ? "border-emerald-200 bg-emerald-50 text-emerald-800"
    : kind === "info" ? "border-blue-200 bg-blue-50 text-blue-800" : "border-red-200 bg-red-50 text-red-700";
  return (
    <div role={kind === "error" ? "alert" : "status"} className={`rounded-lg border p-3 text-sm ${cls}`}>
      {children}
    </div>
  );
}
