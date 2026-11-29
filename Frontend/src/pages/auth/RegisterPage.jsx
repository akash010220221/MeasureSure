import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { UserPlus, Eye, EyeOff, Loader2, AlertCircle, MailCheck } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../../context/AuthContext";
import { parseApiError } from "../../api";
import AuthCard from "../../components/auth/AuthCard";
import ResendVerification from "../../components/auth/ResendVerification";
import { useT } from "../../i18n";

const EMPTY = {
  first_name: "", last_name: "", email: "", username: "",
  organization: "", phone: "", password: "", password2: "",
};

const inputClass = (hasError) =>
  "w-full rounded-lg border px-4 py-2.5 text-gray-800 focus:outline-none focus:ring-2 " +
  (hasError
    ? "border-red-400 focus:border-red-500 focus:ring-red-500/20"
    : "border-gray-300 focus:border-[#1a3a6b] focus:ring-[#1a3a6b]/20");

function Field({ label, name, required, error, children }) {
  const { t } = useT();
  return (
    <div>
      <label htmlFor={name} className="mb-1.5 block text-sm font-medium text-gray-700">
        {t(label)} {required && <span className="text-red-500">*</span>}
      </label>
      {children}
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  );
}

export default function RegisterPage() {
  const { t, lang } = useT();
  const { register, user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const [form, setForm] = useState(EMPTY);
  const [agreed, setAgreed] = useState(false);
  const [smsOptIn, setSmsOptIn] = useState(false);
  const [show, setShow] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [registeredEmail, setRegisteredEmail] = useState("");

  if (user) return <Navigate to="/" replace />;

  if (registeredEmail) {
    return (
      <AuthCard icon={MailCheck} iconBg="bg-green-100" iconColor="text-green-700"
        title={t("Check your email")} subtitle={t("One more step to activate your account")}>
        <div className="space-y-5 text-center">
          <p className="text-sm text-gray-700">{t("We've sent a verification link to")}{" "}<b className="break-all">{registeredEmail}</b>{t(". Click the link in that email, then sign in.")}</p>
          <p className="text-xs text-gray-500">{t("Can't find it? Check your spam folder. The link expires in 3 days.")}</p>
          <div className="flex justify-center">
            <ResendVerification email={registeredEmail} />
          </div>
          <button onClick={() => navigate("/login", { state: { ...location.state, email: registeredEmail } })}
            className="text-sm font-semibold text-[#1a3a6b] hover:underline">{t("Go to Sign In")}</button>
        </div>
      </AuthCard>
    );
  }

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    if (fieldErrors[e.target.name]) setFieldErrors({ ...fieldErrors, [e.target.name]: "" });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    // Quick client-side checks; the server re-validates everything
    if (form.password !== form.password2) {
      setFieldErrors({ password2: "Passwords do not match." });
      return;
    }
    if (!agreed) {
      setError(t("Please accept the Terms of Use and Privacy Policy."));
      return;
    }

    setLoading(true);
    try {
      await register({ ...form, email: form.email.trim(), preferred_language: lang, sms_notifications: smsOptIn });
      // The account must be verified by email before the first sign-in
      setRegisteredEmail(form.email.trim().toLowerCase());
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setError(message);
      setFieldErrors(fields);
    } finally {
      setLoading(false);
    }
  };

  const input = (name, props = {}) => (
    <input id={name} name={name} value={form[name]} onChange={handleChange}
      className={inputClass(fieldErrors[name])} {...props} />
  );

  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center px-4 py-16">
      <div className="w-full max-w-lg">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center
                          rounded-full bg-[#f4a700]">
            <UserPlus size={28} className="text-[#1a3a6b]" />
          </div>
          <h2 className="text-2xl font-bold text-[#1a3a6b]">{t("Create Account")}</h2>
          <p className="mt-1 text-sm text-gray-500">{t("Register as an Applicant on the MeasureSure Portal")}</p>
        </div>

        <div className="rounded-2xl bg-white p-8 shadow-lg border border-gray-100">
          {error && (
            <div role="alert"
              className="mb-5 flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
              <AlertCircle size={18} className="mt-0.5 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form className="space-y-5" onSubmit={handleSubmit}>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <Field label={t("First Name")} name="first_name" required error={fieldErrors.first_name}>
                {input("first_name", { placeholder: t("First name"), required: true, autoComplete: "given-name" })}
              </Field>
              <Field label={t("Last Name")} name="last_name" required error={fieldErrors.last_name}>
                {input("last_name", { placeholder: t("Last name"), required: true, autoComplete: "family-name" })}
              </Field>
            </div>

            <Field label={t("Email Address")} name="email" required error={fieldErrors.email}>
              {input("email", { type: "email", placeholder: "you@example.com", required: true, autoComplete: "email" })}
            </Field>

            <Field label={t("Username")} name="username" required error={fieldErrors.username}>
              {input("username", { placeholder: t("Choose a username"), required: true, autoComplete: "username" })}
            </Field>

            <Field label={t("Organization / Business Name")} name="organization" error={fieldErrors.organization}>
              {input("organization", { placeholder: t("e.g. ABC Weighing Solutions"), autoComplete: "organization" })}
            </Field>

            <Field label={t("Phone Number")} name="phone" error={fieldErrors.phone}>
              {input("phone", { type: "tel", placeholder: t("+91 XXXXX XXXXX"), autoComplete: "tel" })}
            </Field>

            <Field label={t("Password")} name="password" required error={fieldErrors.password}>
              <div className="relative">
                {input("password", {
                  type: show ? "text" : "password", placeholder: t("Min. 8 characters"),
                  required: true, minLength: 8, autoComplete: "new-password",
                })}
                <button type="button" onClick={() => setShow(!show)}
                  aria-label={show ? t("Hide password") : t("Show password")}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400">
                  {show ? <EyeOff size={18}/> : <Eye size={18}/>}
                </button>
              </div>
            </Field>

            <Field label={t("Confirm Password")} name="password2" required error={fieldErrors.password2}>
              {input("password2", {
                type: "password", placeholder: t("Re-enter password"),
                required: true, autoComplete: "new-password",
              })}
            </Field>

            <label className="flex items-start gap-2 text-sm text-gray-600 cursor-pointer">
              <input type="checkbox" className="mt-0.5 rounded"
                checked={smsOptIn} onChange={(e) => setSmsOptIn(e.target.checked)} />
              <span>{t("Send me SMS updates about my applications on the phone number above")}</span>
            </label>

            <label className="flex items-start gap-2 text-sm text-gray-600 cursor-pointer">
              <input type="checkbox" className="mt-0.5 rounded"
                checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />
              <span>{t("I agree to the")}{" "}<Link to="/" className="text-[#1a3a6b] hover:underline">{t("Terms of Use")}</Link>{" "}{t("and")}{" "}<Link to="/" className="text-[#1a3a6b] hover:underline">{t("Privacy Policy")}</Link></span>
            </label>

            <button type="submit" disabled={loading}
              className="flex w-full items-center justify-center gap-2 rounded-lg
                         bg-[#f4a700] py-3 font-bold text-[#1a3a6b]
                         hover:bg-[#e09900] transition-colors disabled:opacity-60">
              {loading && <Loader2 size={18} className="animate-spin" />}
              {loading ? t("Creating account…") : t("Create Account")}
            </button>
          </form>

          <div className="mt-6 text-center text-sm text-gray-500">{t("Already have an account?")}{" "}
            <Link to="/login" state={location.state}
              className="font-semibold text-[#1a3a6b] hover:underline">{t("Sign In")}</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
