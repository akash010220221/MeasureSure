import { useState } from "react";
import {
  UserCircle, Save, Loader2, KeyRound, Eye, EyeOff, CheckCircle2, AlertCircle, BadgeCheck,
} from "lucide-react";
import api, { parseApiError } from "../api";
import { useAuth } from "../context/AuthContext";
import { inputClass } from "../constants/forms";
import { useT } from "../i18n";

const PROFILE_FIELDS = ["first_name", "last_name", "username", "phone", "organization",
  "preferred_language", "sms_notifications"];
const DEFAULTS = { preferred_language: "en", sms_notifications: false };

function Message({ msg }) {
  const { t } = useT();
  if (!msg) return null;
  return (
    <p role={msg.ok ? "status" : "alert"}
      className={`flex items-start gap-2 rounded-lg p-3 text-sm ${msg.ok ? "bg-green-50 text-green-800" : "bg-red-50 text-red-700"}`}>
      {msg.ok ? <CheckCircle2 size={18} className="mt-0.5 shrink-0" /> : <AlertCircle size={18} className="mt-0.5 shrink-0" />}
      <span>{t(msg.text)}</span>
    </p>
  );
}

function Field({ id, label, error, children, hint }) {
  const { t } = useT();
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium text-gray-700">{t(label)}</label>
      {children}
      {hint && !error && <p className="mt-1 text-xs text-gray-400">{hint}</p>}
      {error && <p className="mt-1 text-xs text-red-600">{error}</p>}
    </div>
  );
}

function ProfileForm() {
  const { t, setLang } = useT();
  const { user, setUser } = useAuth();
  const initial = Object.fromEntries(PROFILE_FIELDS.map((f) => [f, user[f] ?? DEFAULTS[f] ?? ""]));
  const [form, setForm] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const [errors, setErrors] = useState({});

  const dirty = PROFILE_FIELDS.some((f) => form[f] !== (user[f] ?? DEFAULTS[f] ?? ""));
  const change = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setMsg(null);
    if (errors[e.target.name]) setErrors({ ...errors, [e.target.name]: "" });
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    setErrors({});
    try {
      const { data } = await api.patch("auth/profile/", form);
      setUser(data);
      setLang(data.preferred_language);
      setMsg({ ok: true, text: t("Profile updated.") });
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setErrors(fields);
      setMsg({ ok: false, text: message });
    } finally {
      setBusy(false);
    }
  };

  const input = (name, props = {}) => (
    <input id={`pf-${name}`} name={name} value={form[name]} onChange={change}
      className={inputClass(errors[name])} {...props} />
  );

  return (
    <form onSubmit={submit} className="space-y-5">
      <Message msg={msg} />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Field id="pf-first_name" label={t("First name")} error={errors.first_name}>
          {input("first_name", { required: true, autoComplete: "given-name" })}
        </Field>
        <Field id="pf-last_name" label={t("Last name")} error={errors.last_name}>
          {input("last_name", { required: true, autoComplete: "family-name" })}
        </Field>
        <Field id="pf-username" label={t("Username")} error={errors.username}>
          {input("username", { required: true, autoComplete: "username" })}
        </Field>
        <Field id="pf-phone" label={t("Phone")} error={errors.phone} hint="e.g. +91 98765 43210">
          {input("phone", { type: "tel", autoComplete: "tel" })}
        </Field>
        <div className="sm:col-span-2">
          <Field id="pf-organization" label={t("Organization / Business name")} error={errors.organization}>
            {input("organization", { autoComplete: "organization" })}
          </Field>
        </div>
      </div>
      <fieldset className="space-y-3 rounded-xl bg-gray-50 p-4">
        <legend className="px-1 text-sm font-semibold text-gray-700">{t("Notifications")}</legend>
        <div className="flex flex-wrap items-center gap-3">
          <label htmlFor="pf-preferred_language" className="text-sm text-gray-700">
            {t("Language for emails and SMS")}
          </label>
          <select id="pf-preferred_language" name="preferred_language" value={form.preferred_language}
            onChange={change}
            className="rounded-lg border border-gray-300 bg-white px-3 py-1.5 text-sm focus:border-[#1a3a6b] focus:outline-none">
            <option value="en">English</option>
            <option value="hi">हिन्दी (Hindi)</option>
          </select>
        </div>
        <label className="flex items-start gap-2 text-sm text-gray-700">
          <input type="checkbox" className="mt-0.5 rounded" checked={form.sms_notifications}
            onChange={(e) => { setForm({ ...form, sms_notifications: e.target.checked }); setMsg(null); }} />
          <span>
            {t("Send me SMS updates on my phone number")}
            <span className="block text-xs text-gray-500">
              {t("Inspection dates, approvals, payment updates and certificate expiry reminders.")}
            </span>
          </span>
        </label>
      </fieldset>
      <button type="submit" disabled={busy || !dirty}
        className="inline-flex items-center gap-2 rounded-lg bg-[#1a3a6b] px-5 py-2.5 text-sm font-semibold
                   text-white hover:bg-[#152f58] disabled:opacity-40">
        {busy ? <Loader2 size={16} className="animate-spin" /> : <Save size={16} />}{" "}{t("Save changes")}</button>
    </form>
  );
}

function ChangePasswordForm() {
  const { t } = useT();
  const { replaceTokens } = useAuth();
  const EMPTY = { current_password: "", new_password: "", new_password2: "" };
  const [form, setForm] = useState(EMPTY);
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);
  const [errors, setErrors] = useState({});

  const change = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setMsg(null);
    if (errors[e.target.name]) setErrors({ ...errors, [e.target.name]: "" });
  };

  const submit = async (e) => {
    e.preventDefault();
    setMsg(null);
    setErrors({});
    if (form.new_password !== form.new_password2) {
      setErrors({ new_password2: "Passwords do not match." });
      return;
    }
    setBusy(true);
    try {
      const { data } = await api.post("auth/change-password/", form);
      replaceTokens(data);  // old tokens were revoked; keep this device signed in
      setForm(EMPTY);
      setMsg({ ok: true, text: data.message });
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setErrors(fields);
      setMsg({ ok: false, text: message });
    } finally {
      setBusy(false);
    }
  };

  const pw = (name, autoComplete) => (
    <input id={`cp-${name}`} name={name} type={show ? "text" : "password"} required
      autoComplete={autoComplete} value={form[name]} onChange={change}
      className={inputClass(errors[name])} />
  );

  return (
    <form onSubmit={submit} className="space-y-5">
      <Message msg={msg} />
      <Field id="cp-current_password" label={t("Current password")} error={errors.current_password}>
        {pw("current_password", "current-password")}
      </Field>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Field id="cp-new_password" label={t("New password")} error={errors.new_password}
          hint={t("At least 8 characters, not only numbers.")}>
          {pw("new_password", "new-password")}
        </Field>
        <Field id="cp-new_password2" label={t("Confirm new password")} error={errors.new_password2}>
          {pw("new_password2", "new-password")}
        </Field>
      </div>
      <div className="flex flex-wrap items-center gap-4">
        <button type="submit" disabled={busy}
          className="inline-flex items-center gap-2 rounded-lg bg-[#1a3a6b] px-5 py-2.5 text-sm font-semibold
                     text-white hover:bg-[#152f58] disabled:opacity-60">
          {busy ? <Loader2 size={16} className="animate-spin" /> : <KeyRound size={16} />}{" "}{t("Change password")}</button>
        <button type="button" onClick={() => setShow(!show)}
          className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700">
          {show ? <EyeOff size={15} /> : <Eye size={15} />} {show ? t("Hide") : t("Show")}{" "}{t("passwords")}</button>
      </div>
      <p className="text-xs text-gray-500">{t("Changing your password signs you out on all other devices. You'll get an email confirming the change.")}</p>
    </form>
  );
}

export default function ProfilePage() {
  const { t } = useT();
  const { user } = useAuth();

  return (
    <div className="bg-gray-50 px-4 py-10">
      <div className="mx-auto max-w-3xl space-y-6">
        <div className="flex flex-wrap items-center gap-4">
          <UserCircle size={48} className="text-[#1a3a6b]" />
          <div>
            <h2 className="text-2xl font-bold text-[#1a3a6b]">{t("My Profile")}</h2>
            <p className="flex flex-wrap items-center gap-2 text-sm text-gray-600">
              <span className="break-all">{user.email}</span>
              {user.email_verified && (
                <span className="inline-flex items-center gap-1 rounded-full bg-green-100 px-2 py-0.5 text-xs font-semibold text-green-800">
                  <BadgeCheck size={13} />{" "}{t("Verified")}</span>
              )}
              <span className="rounded-full bg-[#1a3a6b]/10 px-2 py-0.5 text-xs font-semibold text-[#1a3a6b]">
                {t(user.role_display)}
              </span>
            </p>
            <p className="text-xs text-gray-400">{t("Member since")}{" "}{new Date(user.date_joined).toLocaleDateString()}{t(". Your email address and role can only be changed by an administrator.")}</p>
          </div>
        </div>

        <section className="rounded-2xl border border-gray-100 bg-white p-6 shadow">
          <h3 className="mb-4 text-lg font-semibold text-gray-800">{t("Personal details")}</h3>
          <ProfileForm />
        </section>

        <section className="rounded-2xl border border-gray-100 bg-white p-6 shadow">
          <h3 className="mb-4 text-lg font-semibold text-gray-800">{t("Change password")}</h3>
          <ChangePasswordForm />
        </section>
      </div>
    </div>
  );
}
