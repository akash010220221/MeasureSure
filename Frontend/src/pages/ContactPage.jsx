import { useState } from "react";
import { Mail, Phone, MapPin, Clock, Send, Loader2, CheckCircle2, AlertCircle } from "lucide-react";
import api, { parseApiError } from "../api";
import { SITE, addressLines } from "../constants/site";
import { inputClass } from "../constants/forms";
import { useT } from "../i18n";

const EMPTY = { name: "", email: "", subject: "", reference: "", message: "", website: "" };

export default function ContactPage() {
  const { t } = useT();
  const [form, setForm] = useState(EMPTY);
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState("");
  const [error, setError] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});

  const cards = [
    SITE.helpline && { icon: Phone, title: t("Helpline"), lines: [SITE.helpline] },
    SITE.email && { icon: Mail, title: t("Email"), lines: [SITE.email] },
    SITE.address && { icon: MapPin, title: t("Office Address"), lines: addressLines() },
    SITE.hours && { icon: Clock, title: t("Working Hours"), lines: [SITE.hours] },
  ].filter(Boolean);

  const change = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    if (fieldErrors[e.target.name]) setFieldErrors({ ...fieldErrors, [e.target.name]: "" });
  };

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    setFieldErrors({});
    try {
      const { data } = await api.post("contact/", form);
      setSent(data.message);
      setForm(EMPTY);
    } catch (err) {
      const { message, fields } = parseApiError(err);
      setError(err.response?.status === 429
        ? "You have sent several messages recently. Please try again in an hour."
        : message);
      setFieldErrors(fields);
    } finally {
      setBusy(false);
    }
  };

  const field = (name, label, props = {}) => (
    <div>
      <label htmlFor={`ct-${name}`} className="mb-1.5 block text-sm font-medium text-gray-700">{t(label)}</label>
      <input id={`ct-${name}`} name={name} value={form[name]} onChange={change}
        className={inputClass(fieldErrors[name])} {...props} />
      {fieldErrors[name] && <p className="mt-1 text-xs text-red-600">{fieldErrors[name]}</p>}
    </div>
  );

  return (
    <div className="bg-gray-50 min-h-screen">
      <div className="bg-[#1a3a6b] px-6 py-12 text-white text-center">
        <h2 className="text-3xl font-bold mb-2">{t("Contact Us")}</h2>
        <p className="text-blue-300">{t("Questions about an application or certificate? Send us a message.")}</p>
      </div>

      <div className={`mx-auto max-w-6xl px-6 py-14 grid grid-cols-1 gap-10 ${cards.length ? "lg:grid-cols-3" : ""}`}>
        {cards.length > 0 && (
          <div className="space-y-6">
            {cards.map(({ icon: Icon, title, lines }) => (
              <div key={t(title)} className="flex items-start gap-4 rounded-xl border border-gray-100 bg-white p-5 shadow-sm">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#1a3a6b]">
                  <Icon size={18} className="text-[#f4a700]" />
                </div>
                <div>
                  <h4 className="mb-1 font-semibold text-[#1a3a6b]">{t(title)}</h4>
                  {lines.map((l) => <p key={l} className="text-sm text-gray-600 break-words">{l}</p>)}
                </div>
              </div>
            ))}
          </div>
        )}

        <div className={`rounded-2xl border border-gray-100 bg-white p-8 shadow-sm ${cards.length ? "lg:col-span-2" : "mx-auto w-full max-w-2xl"}`}>
          <h3 className="mb-6 text-xl font-bold text-[#1a3a6b]">{t("Send us a message")}</h3>
          {sent ? (
            <div role="status" className="space-y-4 text-center">
              <CheckCircle2 size={40} className="mx-auto text-green-600" />
              <p className="text-gray-700">{sent}</p>
              <button onClick={() => setSent("")} className="text-sm font-semibold text-[#1a3a6b] hover:underline">{t("Send another message")}</button>
            </div>
          ) : (
            <form onSubmit={submit} className="space-y-5">
              {error && (
                <p role="alert" className="flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-red-700">
                  <AlertCircle size={18} className="mt-0.5 shrink-0" /> {error}
                </p>
              )}
              <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
                {field("name", t("Your name"), { required: true, maxLength: 100, autoComplete: "name" })}
                {field("email", t("Email address"), { type: "email", required: true, autoComplete: "email" })}
              </div>
              <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
                {field("subject", t("Subject"), { required: true, maxLength: 150, placeholder: t("e.g. Certificate not received") })}
                {field("reference", t("Request ID (optional)"), { maxLength: 30, placeholder: t("e.g. VR-12") })}
              </div>
              <div>
                <label htmlFor="ct-message" className="mb-1.5 block text-sm font-medium text-gray-700">{t("Message")}</label>
                <textarea id="ct-message" name="message" rows={5} required maxLength={3000}
                  value={form.message} onChange={change} placeholder={t("Describe your question…")}
                  className={inputClass(fieldErrors.message)} />
                {fieldErrors.message && <p className="mt-1 text-xs text-red-600">{fieldErrors.message}</p>}
              </div>
              {/* Honeypot for bots - hidden from people and screen readers */}
              <input name="website" value={form.website} onChange={change} tabIndex={-1}
                autoComplete="off" aria-hidden="true" className="hidden" />
              <button type="submit" disabled={busy}
                className="inline-flex items-center gap-2 rounded-lg bg-[#1a3a6b] px-6 py-3 font-semibold text-white hover:bg-[#152f58] disabled:opacity-60">
                {busy ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}{" "}{t("Send message")}</button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
