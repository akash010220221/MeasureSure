import { Navigate, useLocation } from "react-router-dom";
import { Loader2, ShieldAlert } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useT } from "../i18n";

/**
 * Wrap a page that needs login. Optional `roles` restricts by user.role,
 * e.g. <ProtectedRoute roles={["applicant"]}>.
 * Note: this is UX only — the Django API enforces the real permissions.
 */
export default function ProtectedRoute({ roles, children }) {
  const { t } = useT();
  const { user, initializing } = useAuth();
  const location = useLocation();

  if (initializing) {
    return (
      <div className="flex min-h-[50vh] items-center justify-center gap-2 text-gray-500">
        <Loader2 size={20} className="animate-spin" />{" "}{t("Checking your session…")}</div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  if (roles && !roles.includes(user.role)) {
    return (
      <div className="mx-auto flex min-h-[50vh] max-w-md flex-col items-center justify-center
                      gap-3 px-6 text-center">
        <ShieldAlert size={40} className="text-red-500" />
        <h2 className="text-xl font-bold text-[#1a3a6b]">{t("Access restricted")}</h2>
        <p className="text-sm text-gray-500">{t("This page is only available to")}{" "}{roles.join(" / ")}{" "}{t("accounts. You are signed in as")}{" "}<span className="font-medium">{user.role_display || user.role}</span>.
        </p>
      </div>
    );
  }

  return children;
}
