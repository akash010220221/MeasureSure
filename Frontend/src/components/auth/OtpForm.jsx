import { useEffect, useRef, useState } from "react";
import { AlertCircle, ArrowLeft, CheckCircle2, Clock, Loader2, RotateCcw } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../api";
import { useT } from "../../i18n";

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
  const refs = useRef([]);

  // One tick per second drives both countdowns
  useEffect(() => {
    const id = setInterval(() => {
      setResendIn((s) => (s > 0 ? s - 1 : 0));
      setExpiresIn((s) => (s > 0 ? s - 1 : 0));
    }, 1000);
    return () => clearInterval(id);
  }, []);

  const focusBox = (i) => requestAnimationFrame(() => refs.current[i]?.focus());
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
      focusBox(0);
    }
  };

  const update = (next) => {
    setDigits(next);
    if (error) setError(null);
    if (next.every(Boolean)) submit(next.join(""));
  };

  // Write `raw` digits from box `start` onward (typing, paste, or OS autofill)
  const fill = (start, raw) => {
    const next = [...digits];
    for (let k = 0; k < raw.length && start + k < length; k++) next[start + k] = raw[k];
    focusBox(Math.min(start + raw.length, length - 1));
    update(next);
  };

  const onChange = (i, e) => {
    let raw = e.target.value.replace(/\D/g, "");
    if (!raw) {
      const next = [...digits];
      next[i] = "";
      setDigits(next);
      return;
    }
    if (raw.length === 2 && digits[i]) raw = raw.replace(digits[i], "") || raw.slice(-1); // typed over a digit
    fill(i, raw);
  };

  const onKeyDown = (i, e) => {
    if (e.key === "Backspace" && !digits[i] && i > 0) {
      e.preventDefault();
      const next = [...digits];
      next[i - 1] = "";
      setDigits(next);
      focusBox(i - 1);
    } else if (e.key === "ArrowLeft" && i > 0) {
      e.preventDefault();
      focusBox(i - 1);
    } else if (e.key === "ArrowRight" && i < length - 1) {
      e.preventDefault();
      focusBox(i + 1);
    }
  };

  const onPaste = (i, e) => {
    const raw = e.clipboardData.getData("text").replace(/\D/g, "");
    if (!raw) return;
    e.preventDefault();
    fill(raw.length >= length ? 0 : i, raw);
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
      focusBox(0);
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
        <fieldset disabled={busy || dead}>
          <legend className="sr-only">{t("Verification code")}</legend>
          <div key={shake} className={`flex justify-between gap-2 sm:gap-3 ${shake ? "animate-shake" : ""}`}>
            {digits.map((d, i) => (
              <input
                key={i}
                ref={(el) => { refs.current[i] = el; }}
                value={d}
                onChange={(e) => onChange(i, e)}
                onKeyDown={(e) => onKeyDown(i, e)}
                onPaste={(e) => onPaste(i, e)}
                onFocus={(e) => e.target.select()}
                inputMode="numeric"
                pattern="[0-9]*"
                autoComplete={i === 0 ? "one-time-code" : "off"}
                autoFocus={i === 0}
                aria-label={t("Digit {i} of {n}", { i: i + 1, n: length })}
                aria-invalid={Boolean(error) || undefined}
                className={`h-14 w-full min-w-0 rounded-xl border bg-surface text-center font-mono text-2xl font-semibold
                  text-ink shadow-xs transition-all duration-150 focus:outline-none focus:ring-4 sm:h-16
                  ${error ? "border-red-300 focus:border-danger focus:ring-red-500/10"
                    : d ? "border-primary/50 focus:border-primary focus:ring-primary/10"
                      : "border-line focus:border-primary focus:ring-primary/10"}`}
              />
            ))}
          </div>
        </fieldset>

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
