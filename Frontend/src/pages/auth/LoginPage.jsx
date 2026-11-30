import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { LogIn, Eye, EyeOff, Loader2, AlertCircle, CheckCircle, MailCheck, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../../context/AuthContext";
import { AuthShell } from "../../components/auth/AuthCard";
import { parseApiError } from "../../api";
import { homePathFor } from "../../constants/roles";
import OtpForm from "../../components/auth/OtpForm";
import { useT } from "../../i18n";

const inputClass =
  "w-full rounded-lg border border-gray-300 px-4 py-2.5 text-gray-800 " +
  "focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/15";

export default function LoginPage() {
  const { t } = useT();
  const { login, user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  // Back to the page that sent us here, else the role's home page
  const fromPath = location.state?.from;
  // Success message passed by another page (e.g. after a password reset)
  const notice = location.state?.notice;

  const [form, setForm] = useState({ email: location.state?.email || "", password: "" });
  const [show, setShow] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [errorCode, setErrorCode] = useState("");
  const [otp, setOtp] = useState(null);      // server challenge once the password was accepted

  if (user) return <Navigate to={fromPath || homePathFor(user)} replace />;

  if (otp) {
    const verifying = otp.purpose === "verify_email";
    return (
      <AuthShell icon={verifying ? MailCheck : ShieldCheck}
        title={verifying ? t("Verify your email") : t("Enter your sign-in code")}
        subtitle={verifying
          ? t("Your email address isn't verified yet. The code will verify it and sign you in.")
          : t("For your security, we've emailed you a one-time code.")}
        footnote={t("This is a secure portal. Unauthorized access is prohibited.")}>
        <OtpForm key={otp.challenge} info={otp}
          onVerified={(u) => navigate(fromPath || homePathFor(u), { replace: true })}
          onBack={() => { setOtp(null); setForm((f) => ({ ...f, password: "" })); }}
          backLabel={t("Back to sign in")} />
      </AuthShell>
    );
  }

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setErrorCode("");
    setLoading(true);
    try {
      const result = await login(form.email.trim(), form.password);
      if (result.otp) {
        setOtp(result.otp);                      // step 2: the emailed code
        return;
      }
      navigate(fromPath || homePathFor(result.user), { replace: true });
    } catch (err) {
      const status = err.response?.status;
      const code = err.response?.data?.code || "";
      setErrorCode(code);
      setError(
        status === 401
          ? "Incorrect email or password."
          : status === 429 && !code
            ? "Too many sign-in attempts from this network. Please wait a minute and try again."
            : parseApiError(err).message   // "locked" carries its own text
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthShell icon={LogIn} title={t("Sign In")} subtitle={t("MeasureSure — Online Verification Portal")}
      footnote={t("This is a secure portal. Unauthorized access is prohibited.")}>
          {notice && !error && (
            <div role="status" className="mb-5 flex items-start gap-2 rounded-lg bg-green-50 p-3 text-sm text-green-700">
              <CheckCircle size={18} className="mt-0.5 shrink-0" />
              <span>{notice}</span>
            </div>
          )}
          {error && (
            <div role="alert"
              className="mb-5 space-y-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">
              <div className="flex items-start gap-2">
                <AlertCircle size={18} className="mt-0.5 shrink-0" />
                <span>{error}</span>
              </div>
              {errorCode === "locked" && (
                <Link to="/forgot-password" className="inline-block font-semibold underline">{t("Reset your password")}</Link>
              )}
            </div>
          )}

          <form className="space-y-5" onSubmit={handleSubmit}>
            <div>
              <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-slate-700">{t("Email Address")}</label>
              <input id="email" name="email" type="email" autoComplete="email" required
                value={form.email} onChange={handleChange}
                placeholder={t("you@example.com")} className={inputClass} />
            </div>
            <div>
              <label htmlFor="password" className="mb-1.5 block text-sm font-medium text-slate-700">{t("Password")}</label>
              <div className="relative">
                <input id="password" name="password" type={show ? "text" : "password"}
                  autoComplete="current-password" required
                  value={form.password} onChange={handleChange}
                  placeholder="••••••••" className={`${inputClass} pr-10`} />
                <button type="button" onClick={() => setShow(!show)}
                  aria-label={show ? t("Hide password") : t("Show password")}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400">
                  {show ? <EyeOff size={18}/> : <Eye size={18}/>}
                </button>
              </div>
            </div>
            <div className="flex justify-end text-sm">
              <Link to="/forgot-password"
                className="text-primary hover:underline font-medium">{t("Forgot Password?")}</Link>
            </div>
            <button type="submit" disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-lg
                         bg-primary py-3 font-semibold text-white
                         hover:bg-primary-hover transition-colors disabled:opacity-60">
              {loading && <Loader2 size={18} className="animate-spin" />}
              {loading ? t("Signing in…") : t("Sign In")}
            </button>
          </form>

          <div className="mt-6 text-center text-sm text-slate-500">{t("Don't have an account?")}{" "}
            <Link to="/register" state={location.state}
              className="font-semibold text-primary hover:underline">{t("Register here")}</Link>
          </div>
    </AuthShell>
  );
}
