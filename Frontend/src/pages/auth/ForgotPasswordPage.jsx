import { useState } from "react";
import { Link } from "react-router-dom";
import { KeyRound, Loader2, MailCheck } from "lucide-react";
import api, { parseApiError } from "../../api";
import AuthCard, { Alert } from "../../components/auth/AuthCard";
import { inputClass } from "../../constants/forms";
import { useT } from "../../i18n";

export default function ForgotPasswordPage() {
  const { t } = useT();
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState("");
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("auth/password-reset/", { email: email.trim() });
      setSent(data.message);
    } catch (err) {
      setError(err.response?.status === 429
        ? "Too many reset requests. Please wait a while before trying again."
        : parseApiError(err).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AuthCard icon={KeyRound} title={t("Forgot your password?")}
      subtitle={t("Enter your account email and we'll send you a reset link.")}>
      {sent ? (
        <div className="space-y-5 text-center">
          <MailCheck size={40} className="mx-auto text-green-600" />
          <Alert kind="success">{sent}</Alert>
          <p className="text-sm text-slate-500">{t("Check your inbox and spam folder. The link works once and expires in 1 hour.")}</p>
          <Link to="/login" className="inline-block text-sm font-semibold text-primary hover:underline">{t("Back to Sign In")}</Link>
        </div>
      ) : (
        <form onSubmit={submit} className="space-y-5">
          {error && <Alert>{error}</Alert>}
          <div>
            <label htmlFor="fp-email" className="mb-1.5 block text-sm font-medium text-slate-700">{t("Email Address")}</label>
            <input id="fp-email" type="email" required autoComplete="email" value={email}
              onChange={(e) => setEmail(e.target.value)} placeholder={t("you@example.com")}
              className={inputClass(false)} />
          </div>
          <button type="submit" disabled={busy}
            className="flex w-full items-center justify-center gap-2 rounded-lg bg-primary py-3
                       font-semibold text-white hover:bg-primary-hover disabled:opacity-60">
            {busy && <Loader2 size={18} className="animate-spin" />}{" "}{t("Send reset link")}</button>
          <p className="text-center text-sm text-slate-500">{t("Remembered it?")}{" "}<Link to="/login" className="font-semibold text-primary hover:underline">{t("Sign in")}</Link>
          </p>
        </form>
      )}
    </AuthCard>
  );
}
