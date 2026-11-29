import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { LogIn, Eye, EyeOff, Loader2, AlertCircle, CheckCircle } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../api";
import { homePathFor } from "../../constants/roles";
import ResendVerification from "../../components/auth/ResendVerification";

const inputClass =
  "w-full rounded-lg border border-gray-300 px-4 py-2.5 text-gray-800 " +
  "focus:border-[#1a3a6b] focus:outline-none focus:ring-2 focus:ring-[#1a3a6b]/20";

export default function LoginPage() {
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

  if (user) return <Navigate to={fromPath || homePathFor(user)} replace />;

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setErrorCode("");
    setLoading(true);
    try {
      const loggedIn = await login(form.email.trim(), form.password);
      navigate(fromPath || homePathFor(loggedIn), { replace: true });
    } catch (err) {
      const status = err.response?.status;
      const code = err.response?.data?.code || "";
      setErrorCode(code);
      setError(
        status === 401
          ? "Incorrect email or password."
          : status === 429 && !code
            ? "Too many sign-in attempts from this network. Please wait a minute and try again."
            : parseApiError(err).message   // email_not_verified / locked carry their own text
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center px-4 py-16">
      <div className="w-full max-w-md">
        {/* Header */}
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center
                          rounded-full bg-[#1a3a6b]">
            <LogIn size={28} className="text-[#f4a700]" />
          </div>
          <h2 className="text-2xl font-bold text-[#1a3a6b]">Sign In</h2>
          <p className="mt-1 text-sm text-gray-500">
            MeasureSure — Government Verification Portal
          </p>
        </div>

        {/* Form card */}
        <div className="rounded-2xl bg-white p-8 shadow-lg border border-gray-100">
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
              {errorCode === "email_not_verified" && (
                <ResendVerification email={form.email.trim()} />
              )}
              {errorCode === "locked" && (
                <Link to="/forgot-password" className="inline-block font-semibold underline">
                  Reset your password
                </Link>
              )}
            </div>
          )}

          <form className="space-y-5" onSubmit={handleSubmit}>
            <div>
              <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-gray-700">
                Email Address
              </label>
              <input id="email" name="email" type="email" autoComplete="email" required
                value={form.email} onChange={handleChange}
                placeholder="you@example.com" className={inputClass} />
            </div>
            <div>
              <label htmlFor="password" className="mb-1.5 block text-sm font-medium text-gray-700">
                Password
              </label>
              <div className="relative">
                <input id="password" name="password" type={show ? "text" : "password"}
                  autoComplete="current-password" required
                  value={form.password} onChange={handleChange}
                  placeholder="••••••••" className={`${inputClass} pr-10`} />
                <button type="button" onClick={() => setShow(!show)}
                  aria-label={show ? "Hide password" : "Show password"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400">
                  {show ? <EyeOff size={18}/> : <Eye size={18}/>}
                </button>
              </div>
            </div>
            <div className="flex justify-end text-sm">
              <Link to="/forgot-password"
                className="text-[#1a3a6b] hover:underline font-medium">
                Forgot Password?
              </Link>
            </div>
            <button type="submit" disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-lg
                         bg-[#1a3a6b] py-3 font-semibold text-white
                         hover:bg-[#152f58] transition-colors disabled:opacity-60">
              {loading && <Loader2 size={18} className="animate-spin" />}
              {loading ? "Signing in…" : "Sign In"}
            </button>
          </form>

          <div className="mt-6 text-center text-sm text-gray-500">
            Don't have an account?{" "}
            <Link to="/register" state={location.state}
              className="font-semibold text-[#1a3a6b] hover:underline">
              Register here
            </Link>
          </div>
        </div>

        <p className="mt-6 text-center text-xs text-gray-400">
          This is a secure government portal. Unauthorized access is prohibited.
        </p>
      </div>
    </div>
  );
}
