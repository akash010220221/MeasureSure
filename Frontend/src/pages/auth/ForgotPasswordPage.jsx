import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, Clock, Eye, EyeOff, KeyRound, Loader2, LockKeyhole, RotateCcw } from "lucide-react";
import api, { parseApiError } from "../../api";
import { Alert, AuthShell } from "../../components/auth/AuthCard";
import CodeInput from "../../components/auth/CodeInput";
import { inputClass } from "../../constants/forms";
import { useT } from "../../i18n";

const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

/** Step 2: the emailed code + the new password. */
function ResetWithCode({ email, info, onStartOver }) {
  const { t } = useT();
  const navigate = useNavigate();
  const length = info.code_length || 6;
  const empty = () => Array(length).fill("");

  const [digits, setDigits] = useState(empty);
  const [form, setForm] = useState({ password: "", password2: "" });
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState("");
  const [codeError, setCodeError] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [notice, setNotice] = useState("");
  const [resendIn, setResendIn] = useState(info.resend_in ?? 60);
  const [expiresIn, setExpiresIn] = useState(info.expires_in ?? 600);
  const [shake, setShake] = useState(0);
  const [focusKey, setFocusKey] = useState(0);

  useEffect(() => {
    const id = setInterval(() => {
      setResendIn((s) => (s > 0 ? s - 1 : 0));
      setExpiresIn((s) => (s > 0 ? s - 1 : 0));
    }, 1000);
    return () => clearInterval(id);
  }, []);

  const complete = digits.every(Boolean);

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    setNotice("");
    setFieldErrors({});
    setCodeError(false);
    if (form.password !== form.password2) {
      setFieldErrors({ password2: t("Passwords do not match.") });
      return;
    }
    setBusy(true);
    try {
      await api.post("auth/password-reset/confirm/", { email, code: digits.join(""), ...form });
      navigate("/login", {
        replace: true,
        state: { email, notice: t("Your password has been reset. Sign in with your new password.") },
      });
    } catch (err) {
      const data = err.response?.data || {};
      if (data.code === "otp_invalid") {
        setError(t("That code is not correct or has expired. Check it, or request a new code."));
        setCodeError(true);
        setDigits(empty());
        setShake((n) => n + 1);
        setFocusKey((k) => k + 1);
      } else if (err.response?.status === 429) {
        setError(t("Too many attempts. Please wait a minute and try again."));
      } else {
        const { message, fields } = parseApiError(err);
        setError(message);
        setFieldErrors(fields);
      }
    } finally {
      setBusy(false);
    }
  };

  const resend = async () => {
    setResending(true);
    setError("");
    setCodeError(false);
    try {
      const { data } = await api.post("auth/password-reset/", { email });
      setResendIn(data.resend_in);
      setExpiresIn(data.expires_in);
      setDigits(empty());
      setNotice(t("If an account exists for {email}, a new code has been sent.", { email: info.email_hint }));
      setFocusKey((k) => k + 1);
    } catch (err) {
      setError(err.response?.status === 429
        ? t("Too many reset requests. Please wait a while before trying again.")
        : parseApiError(err).message);
    } finally {
      setResending(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-5">
      <p className="text-sm leading-relaxed text-muted">
        {t("If an account exists for")}{" "}
        <b className="font-semibold text-ink [overflow-wrap:anywhere]">{info.email_hint}</b>
        {t(", we've emailed it a {n}-digit code.", { n: length })}
      </p>

      <div>
        <p className="field-label">{t("Verification code")}</p>
        <CodeInput length={length} value={digits} onChange={(next) => { setDigits(next); setCodeError(false); }}
          disabled={busy} invalid={codeError} shake={shake} focusKey={focusKey} />
      </div>

      <div>
        <label htmlFor="fp-pass" className="field-label">{t("New password")}</label>
        <div className="relative">
          <input id="fp-pass" type={show ? "text" : "password"} required minLength={8}
            autoComplete="new-password" value={form.password}
            onChange={(e) => setForm({ ...form, password: e.target.value })}
            className={`${inputClass(fieldErrors.password)} pr-10`} />
          <button type="button" onClick={() => setShow(!show)}
            aria-label={show ? t("Hide password") : t("Show password")}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-subtle hover:text-ink">
            {show ? <EyeOff size={18} /> : <Eye size={18} />}
          </button>
        </div>
        {fieldErrors.password
          ? <p className="mt-1 text-xs text-red-600">{fieldErrors.password}</p>
          : <p className="mt-1 text-xs text-subtle">{t("Use at least 8 characters, not just numbers, and not similar to your name or email.")}</p>}
      </div>
      <div>
        <label htmlFor="fp-pass2" className="field-label">{t("Confirm new password")}</label>
        <input id="fp-pass2" type={show ? "text" : "password"} required autoComplete="new-password"
          value={form.password2} onChange={(e) => setForm({ ...form, password2: e.target.value })}
          className={inputClass(fieldErrors.password2)} />
        {fieldErrors.password2 && <p className="mt-1 text-xs text-red-600">{fieldErrors.password2}</p>}
      </div>

      {error && <Alert>{error}</Alert>}
      {notice && !error && <Alert kind="success">{notice}</Alert>}

      <button type="submit" disabled={busy || !complete} className="btn btn-primary btn-lg w-full">
        {busy && <Loader2 size={18} className="animate-spin" />}
        {busy ? t("Resetting…") : t("Reset password")}
      </button>

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-5 text-sm">
        <span className={`inline-flex items-center gap-1.5 ${expiresIn ? "text-muted" : "text-danger"}`}>
          <Clock size={15} aria-hidden="true" />
          {expiresIn ? t("Code expires in {time}", { time: mmss(expiresIn) }) : t("Code expired")}
        </span>
        <button type="button" onClick={resend} disabled={resendIn > 0 || resending}
          className="inline-flex items-center gap-1.5 font-semibold text-primary hover:underline disabled:cursor-not-allowed disabled:text-subtle disabled:no-underline">
          {resending ? <Loader2 size={15} className="animate-spin" /> : <RotateCcw size={15} aria-hidden="true" />}
          {resendIn > 0 ? t("Resend code in {s}s", { s: resendIn }) : t("Resend code")}
        </button>
      </div>

      <p className="text-xs leading-relaxed text-subtle">
        {t("Can't find the email? Check your spam folder. Never share this code with anyone.")}
      </p>
      <button type="button" onClick={onStartOver}
        className="inline-flex items-center gap-1.5 text-sm font-medium text-muted hover:text-ink">
        <ArrowLeft size={15} aria-hidden="true" /> {t("Use a different email")}
      </button>
    </form>
  );
}

export default function ForgotPasswordPage() {
  const { t } = useT();
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [info, setInfo] = useState(null);          // server reply once a code was (maybe) sent

  const requestCode = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { data } = await api.post("auth/password-reset/", { email: email.trim() });
      setInfo(data);
    } catch (err) {
      setError(err.response?.status === 429
        ? t("Too many reset requests. Please wait a while before trying again.")
        : parseApiError(err).message);
    } finally {
      setBusy(false);
    }
  };

  if (info) {
    return (
      <AuthShell icon={LockKeyhole} title={t("Reset your password")}
        subtitle={t("Enter the code we emailed you and choose a new password.")}>
        <ResetWithCode key={info.email_hint} email={email.trim().toLowerCase()} info={info}
          onStartOver={() => setInfo(null)} />
      </AuthShell>
    );
  }

  return (
    <AuthShell icon={KeyRound} title={t("Forgot your password?")}
      subtitle={t("Enter your account email and we'll send you a code to reset your password.")}>
      <form onSubmit={requestCode} className="space-y-5">
        {error && <Alert>{error}</Alert>}
        <div>
          <label htmlFor="fp-email" className="field-label">{t("Email Address")}</label>
          <input id="fp-email" type="email" required autoComplete="email" autoFocus value={email}
            onChange={(e) => setEmail(e.target.value)} placeholder={t("you@example.com")}
            className={inputClass(false)} />
        </div>
        <button type="submit" disabled={busy} className="btn btn-primary btn-lg w-full">
          {busy && <Loader2 size={18} className="animate-spin" />}
          {t("Send code")}
        </button>
        <p className="text-center text-sm text-muted">
          {t("Remembered it?")}{" "}
          <Link to="/login" className="font-semibold text-primary hover:underline">{t("Sign in")}</Link>
        </p>
      </form>
    </AuthShell>
  );
}
