import { useT } from "../../i18n";
/** Shared frame for the small auth pages (forgot / reset password, verify email). */
export default function AuthCard({ icon: Icon, iconBg = "bg-[#1a3a6b]", iconColor = "text-[#f4a700]",
  title, subtitle, children }) {
  const { t } = useT();
  return (
    <div className="min-h-[70vh] bg-gray-50 flex items-center justify-center px-4 py-16">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <div className={`mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full ${iconBg}`}>
            <Icon size={28} className={iconColor} />
          </div>
          <h2 className="text-2xl font-bold text-[#1a3a6b]">{t(title)}</h2>
          {subtitle && <p className="mt-1 text-sm text-gray-500">{subtitle}</p>}
        </div>
        <div className="rounded-2xl border border-gray-100 bg-white p-8 shadow-lg">{children}</div>
      </div>
    </div>
  );
}

export function Alert({ kind = "error", children }) {
  const cls = kind === "success"
    ? "bg-green-50 text-green-800"
    : kind === "info" ? "bg-blue-50 text-blue-800" : "bg-red-50 text-red-700";
  return (
    <div role={kind === "error" ? "alert" : "status"} className={`rounded-lg p-3 text-sm ${cls}`}>
      {children}
    </div>
  );
}
