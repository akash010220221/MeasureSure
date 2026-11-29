import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { LockKeyhole, Loader2, Eye, EyeOff } from "lucide-react";
import api, { parseApiError } from "../../api";
import AuthCard, { Alert } from "../../components/auth/AuthCard";
import { inputClass } from "../../constants/forms";
import { useT } from "../../i18n";

export default function ResetPasswordPage() {
  const { t } = useT();
  const { uid, token } = useParams();
  const navigate = useNavigate();
  const [form, setForm] = useState({ password: "", password2: "" });
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [badLink, setBadLink] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setFieldErrors({});
    if (form.password !== form.password2) {
      setFieldErrors({ password2: "Passwords do not match." });
      return;
    }
    setBusy(true);
    try {
      await api.post("auth/password-reset/confirm/", { uid, token, ...form });
      navigate("/login", { replace: true, state: { notice: "Your password has been reset. Sign in with your new password." } });
    } catch (err) {
      const { message, fields } = parseApiError(err);
      if (err.response?.data?.code === "invalid_token") setBadLink(true);
      setError(message);
      setFieldErrors(fields);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthCard icon={LockKeyhole} title={t("Choose a new password")}
      subtitle={t("Use at least 8 characters, not just numbers, and not similar to your name or email.")}>
      {badLink ? (
        <div className="space-y-4 text-center">
          <Alert>{error}</Alert>
          <Link to="/forgot-password"
            className="inline-block rounded-lg bg-primary px-5 py-2.5 text-sm font-semibold text-white hover:bg-primary-hover">{t("Request a new link")}</Link>
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-5">
          {error && <Alert>{error}</Alert>}
          <div>
            <label htmlFor="rp-pass" className="mb-1.5 block text-sm font-medium text-slate-700">{t("New password")}</label>
            <div className="relative">
              <input id="rp-pass" type={show ? "text" : "password"} required minLength={8}
                autoComplete="new-password" value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                className={`${inputClass(fieldErrors.password)} pr-10`} />
              <button type="button" onClick={() => setShow(!show)}
                aria-label={show ? t("Hide password") : t("Show password")}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                {show ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
            {fieldErrors.password && <p className="mt-1 text-xs text-red-600">{fieldErrors.password}</p>}
          </div>
          <div>
            <label htmlFor="rp-pass2" className="mb-1.5 block text-sm font-medium text-slate-700">{t("Confirm new password")}</label>
            <input id="rp-pass2" type="password" required autoComplete="new-password" value={form.password2}
              onChange={(e) => setForm({ ...form, password2: e.target.value })}
              className={inputClass(fieldErrors.password2)} />
            {fieldErrors.password2 && <p className="mt-1 text-xs text-red-600">{fieldErrors.password2}</p>}
          </div>
          <button type="submit" disabled={busy}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary py-3
                       font-semibold text-white hover:bg-primary-hover disabled:opacity-60">
            {busy && <Loader2 size={18} className="animate-spin" />}{" "}{t("Reset password")}</button>
        </form>
      )}
    </AuthCard>
  );
}
