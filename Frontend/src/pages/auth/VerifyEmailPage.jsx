import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { MailCheck, MailX, Loader2 } from "lucide-react";
import api, { parseApiError } from "../../api";
import AuthCard, { Alert } from "../../components/auth/AuthCard";
import ResendVerification from "../../components/auth/ResendVerification";
import { inputClass } from "../../constants/forms";

/** Opened from the link in the verification email: /verify-email/:token */
export default function VerifyEmailPage() {
  const { token } = useParams();
  const [result, setResult] = useState({ token: null, ok: false, message: "", email: "" });
  const [resendEmail, setResendEmail] = useState("");

  useEffect(() => {
    let cancelled = false;
    api
      .post("auth/verify-email/", { token })
      .then(({ data }) => !cancelled && setResult({ token, ok: true, message: data.message, email: data.email }))
      .catch((err) => !cancelled && setResult({ token, ok: false, message: parseApiError(err).message, email: "" }));
    return () => { cancelled = true; };
  }, [token]);

  if (result.token !== token) {
    return (
      <AuthCard icon={Loader2} title="Verifying your email…">
        <p className="flex items-center justify-center gap-2 text-sm text-gray-500">
          <Loader2 size={18} className="animate-spin" /> Please wait a moment.
        </p>
      </AuthCard>
    );
  }

  return result.ok ? (
    <AuthCard icon={MailCheck} iconBg="bg-green-100" iconColor="text-green-700" title="Email verified">
      <div className="space-y-5 text-center">
        <Alert kind="success">{result.message}</Alert>
        <Link to="/login" state={{ email: result.email }}
          className="inline-block rounded-lg bg-[#1a3a6b] px-6 py-2.5 text-sm font-semibold text-white hover:bg-[#152f58]">
          Sign In
        </Link>
      </div>
    </AuthCard>
  ) : (
    <AuthCard icon={MailX} iconBg="bg-red-100" iconColor="text-red-700" title="Verification failed">
      <div className="space-y-5">
        <Alert>{result.message}</Alert>
        <div className="space-y-2">
          <label htmlFor="ve-email" className="block text-sm font-medium text-gray-700">
            Enter your email to get a new link
          </label>
          <input id="ve-email" type="email" value={resendEmail} placeholder="you@example.com"
            onChange={(e) => setResendEmail(e.target.value)} className={inputClass(false)} />
          <ResendVerification email={resendEmail.trim()} />
        </div>
      </div>
    </AuthCard>
  );
}
