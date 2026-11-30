import { useEffect, useState } from "react";
import { AlertCircle, ArrowLeft, CheckCircle2, Clock, Loader2, RotateCcw } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../api";
import { useT } from "../../i18n";
import CodeInput from "./CodeInput";

const mmss = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;

/** Readable, translated text for the server's OTP error codes. */
function errorText(t, err) {
  if (!err.response) return t("Cannot reach the server. Please check your connection and try again.");
  const data = err.response.data || {};
  switch (data.code) {
    case "otp_invalid":
      return data.attempts_left === 1
        ? t("That code is not correct. 1 attempt left.")
        : t("That code is not correct. {n} attempts left.", { n: data.attempts_left });
    case "otp_locked":       return t("Too many incorrect codes. Request a new code.");
    case "otp_expired":      return t("This code has expired. Request a new code.");
    case "otp_session_invalid": return t("This verification step has expired. Please start again.");
    case "otp_resend_wait":  return t("Please wait a moment before asking for a new code.");
    case "otp_resend_limit": return t("Too many codes requested. Please start again.");
    default:
      return err.response.status === 429
        ? t("Too many attempts. Please wait a minute and try again.")
        : parseApiError(err).message;
  }
}

/**
 * Second step of sign-in / registration: the 6-digit code emailed by the server.
 * `info` is the server's challenge ({ challenge, email_hint, expires_in, resend_in, … }).
 * Signs the user in on success and calls onVerified(user).
 */
export default function OtpForm({ info, onVerified, onBack, backLabel }) {
  const { t } = useT();
  const { verifyOtp, resendOtp } = useAuth();
  const length = info.code_length || 6;
  const empty = () => Array(length).fill("");

  const [digits, setDigits] = useState(empty);
  const [busy, setBusy] = useState(false);
  const [resending, setResending] = useState(false);
  const [error, setError] = useState(null);            // { code, text }
  const [notice, setNotice] = useState("");
  const [resendIn, setResendIn] = useState(info.resend_in ?? 60);
  const [expiresIn, setExpiresIn] = useState(info.expires_in ?? 600);
  const [resendsLeft, setResendsLeft] = useState(info.resends_left ?? 4);
  const [shake, setShake] = useState(0);
  const [focusKey, setFocusKey] = useState(0);         // bump to refocus the first box

  // One tick per second drives both countdowns
  useEffect(() => {
    const id = setInterval(() => {
      setResendIn((s) => (s > 0 ? s - 1 : 0));
      setExpiresIn((s) => (s > 0 ? s - 1 : 0));
    }, 1000);
    return () => clearInterval(id);
  }, []);

  const dead = error?.code === "otp_session_invalid" || error?.code === "otp_resend_limit";

  const submit = async (code) => {
    if (busy) return;
    setBusy(true);
    setError(null);
    setNotice("");
    try {
      const user = await verifyOtp(info.challenge, code);
      onVerified?.(user);
    } catch (err) {
      setError({ code: err.response?.data?.code || "", text: errorText(t, err) });
      setDigits(empty());
      setShake((n) => n + 1);
      setBusy(false);
      setFocusKey((k) => k + 1);
    }
  };

  const update = (next) => {
    setDigits(next);
    if (error) setError(null);
  };

  const resend = async () => {
    setResending(true);
    setError(null);
    setNotice("");
    try {
      const data = await resendOtp(info.challenge);
      setResendIn(data.resend_in);
      setExpiresIn(data.expires_in);
      setResendsLeft(data.resends_left);
      setDigits(empty());
      setNotice(t("A new code has been sent to {email}.", { email: info.email_hint }));
      setFocusKey((k) => k + 1);
    } catch (err) {
      const data = err.response?.data || {};
      if (data.code === "otp_resend_wait") setResendIn(data.resend_in || 30);
      if (data.code === "otp_resend_limit") setResendsLeft(0);
      setError({ code: data.code || "", text: errorText(t, err) });
    } finally {
      setResending(false);
    }
  };

  const complete = digits.every(Boolean);

  return (
    <div className="space-y-6">
      <p className="text-sm leading-relaxed text-muted">
        {t("We sent a {n}-digit code to", { n: length })}{" "}
        <b className="font-semibold text-ink [overflow-wrap:anywhere]">{info.email_hint}</b>.{" "}
        {t("Enter it below to continue.")}
      </p>

      <form onSubmit={(e) => { e.preventDefault(); if (complete) submit(digits.join("")); }} className="space-y-5">
        <CodeInput length={length} value={digits} onChange={update} onComplete={submit}
          disabled={busy || dead} invalid={Boolean(error)} shake={shake} focusKey={focusKey} />

        {error && (
          <div role="alert" className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            <AlertCircle size={17} className="mt-0.5 shrink-0" aria-hidden="true" />
            <span>{error.text}</span>
          </div>
        )}
        {notice && !error && (
          <div role="status" className="flex items-start gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
            <CheckCircle2 size={17} className="mt-0.5 shrink-0" aria-hidden="true" />
            <span>{notice}</span>
          </div>
        )}

        {!dead && (
          <button type="submit" disabled={!complete || busy} className="btn btn-primary btn-lg w-full">
            {busy && <Loader2 size={18} className="animate-spin" />}
            {busy ? t("Verifying…") : t("Verify and continue")}
          </button>
        )}
      </form>

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-5 text-sm">
        {!dead ? (
          <span className={`inline-flex items-center gap-1.5 ${expiresIn ? "text-muted" : "text-danger"}`} aria-live="off">
            <Clock size={15} aria-hidden="true" />
            {expiresIn ? t("Code expires in {time}", { time: mmss(expiresIn) }) : t("Code expired")}
          </span>
        ) : <span />}

        {!dead && resendsLeft > 0 && (
          <button type="button" onClick={resend} disabled={resendIn > 0 || resending}
            className="inline-flex items-center gap-1.5 font-semibold text-primary hover:underline disabled:cursor-not-allowed disabled:text-subtle disabled:no-underline">
            {resending ? <Loader2 size={15} className="animate-spin" /> : <RotateCcw size={15} aria-hidden="true" />}
            {resendIn > 0 ? t("Resend code in {s}s", { s: resendIn }) : t("Resend code")}
          </button>
        )}
      </div>

      <p className="text-xs leading-relaxed text-subtle">
        {t("Can't find the email? Check your spam folder. Never share this code with anyone.")}
      </p>

      {onBack && (
        <button type="button" onClick={onBack}
          className={`inline-flex items-center gap-1.5 text-sm font-medium ${dead ? "btn btn-secondary w-full" : "text-muted hover:text-ink"}`}>
          <ArrowLeft size={15} aria-hidden="true" /> {backLabel || t("Back")}
        </button>
      )}
    </div>
  );
}
