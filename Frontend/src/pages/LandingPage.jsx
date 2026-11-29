import { Link } from "react-router-dom";
import {
  ShieldCheck, FileText, Search, Award,
  CheckCircle, ArrowRight, Scale,
  AlertCircle, Phone
} from "lucide-react";
import { useT, msg } from "../i18n";

const SERVICES = [
  {
    icon: FileText,
    title: msg("Apply for Verification"),
    desc: msg("Submit your instrument verification application online with supporting documents."),
    to: "/submit",
    color: "bg-blue-50 border-blue-200 text-blue-700",
    btn: msg("Apply Now"),
  },
  {
    icon: Search,
    title: msg("Track Application"),
    desc: msg("Monitor the real-time status of your submitted verification application."),
    to: "/track",
    color: "bg-amber-50 border-amber-200 text-amber-700",
    btn: msg("Track Now"),
  },
  {
    icon: Award,
    title: msg("Download Certificate"),
    desc: msg("Download your digitally signed verification certificate after approval."),
    to: "/login",
    color: "bg-green-50 border-green-200 text-green-700",
    btn: msg("Login to Download"),
  },
  {
    icon: ShieldCheck,
    title: msg("Verify Certificate"),
    desc: msg("Verify the authenticity of any issued verification certificate via QR code."),
    to: "/verify-certificate",
    color: "bg-purple-50 border-purple-200 text-purple-700",
    btn: msg("Verify Now"),
  },
];

// What the system actually does (no made-up figures)
const HIGHLIGHTS = [
  { value: "Online",  label: msg("Apply, upload documents & pay") },
  { value: "Live",    label: msg("Status tracking with email updates") },
  { value: "MPE",     label: msg("Checked automatically (OIML R 76)") },
  { value: "QR",      label: msg("Verifiable digital certificates") },
];

const HOW_IT_WORKS = [
  { step: "01", title: msg("Register & Login"),    desc: msg("Create your applicant account and log in to the portal.") },
  { step: "02", title: msg("Register Instrument"), desc: msg("Add your weighing or measuring instrument details to the system.") },
  { step: "03", title: msg("Submit Application"),  desc: msg("Fill the verification application and upload required documents.") },
  { step: "04", title: msg("Inspection"),          desc: msg("A verification officer reviews and schedules a physical inspection.") },
  { step: "05", title: msg("Get Certificate"),     desc: msg("Download your digitally signed verification certificate online.") },
];

export default function LandingPage() {
  const { t } = useT();
  return (
    <div className="bg-white">

      {/* ── Hero section ──────────────────────────────────────────────── */}
      <section className="relative overflow-hidden bg-gradient-to-br
                           from-[#1a3a6b] via-[#1e4480] to-[#0d2240]
                           px-6 py-20 text-white">
        {/* Decorative pattern */}
        <div className="absolute inset-0 opacity-5"
          style={{
            backgroundImage: "radial-gradient(circle, #ffffff 1px, transparent 1px)",
            backgroundSize: "32px 32px",
          }}
        />

        <div className="relative mx-auto max-w-7xl">
          <div className="grid grid-cols-1 items-center gap-12 lg:grid-cols-2">

            {/* Left — text */}
            <div>
              <div className="mb-4 inline-flex items-center gap-2 rounded-full
                              bg-white/10 px-4 py-1.5 text-sm text-blue-200">
                <ShieldCheck size={14} />{t("Legal Metrology · Online Verification")}</div>
              <h2 className="mb-6 text-4xl font-extrabold leading-tight lg:text-5xl">{t("Online Verification of")}<br />
                <span className="text-[#f4a700]">{t("Weighing & Measuring")}</span><br />{t("Instruments")}</h2>
              <p className="mb-8 max-w-lg text-lg leading-relaxed text-blue-200">{t("Digitized verification and certification under the Legal Metrology Act. Apply online, track progress, and receive your certificate — all from one secure portal.")}</p>
              <div className="flex flex-wrap gap-4">
                <Link to="/register"
                  className="flex items-center gap-2 rounded-lg bg-[#f4a700]
                             px-7 py-3.5 font-bold text-[#1a3a6b]
                             hover:bg-[#e09900] transition-colors shadow-lg">
                  <FileText size={18} />{t("Apply for Verification")}</Link>
                <Link to="/track"
                  className="flex items-center gap-2 rounded-lg border-2
                             border-white/40 px-7 py-3.5 font-medium text-white
                             hover:border-white hover:bg-white/10 transition-colors">
                  <Search size={18} />{t("Track Application")}</Link>
              </div>
            </div>

            {/* Right — info card */}
            <div className="rounded-2xl bg-white/10 p-8 backdrop-blur-sm
                            border border-white/20">
              <h3 className="mb-5 flex items-center gap-2 text-lg font-semibold">
                <AlertCircle size={20} className="text-[#f4a700]" />{t("Instruments Covered")}</h3>
              <ul className="space-y-3 text-sm text-blue-100">
                {[
                  "Electronic & mechanical weighing scales",
                  "Platform, crane and hopper scales",
                  "Retail and commercial weighing machines",
                  "Liquid and dry commodity measures",
                  "Taximeter and auto-rickshaw meters",
                  "Medical weighing equipment",
                  "Industrial precision instruments",
                ].map((item) => (
                  <li key={item} className="flex items-center gap-2">
                    <CheckCircle size={15} className="shrink-0 text-[#f4a700]" />
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </section>

      {/* ── Highlights bar ────────────────────────────────────────────── */}
      <section className="bg-[#f4a700] px-6 py-6">
        <div className="mx-auto grid max-w-7xl grid-cols-2 gap-4 md:grid-cols-4">
          {HIGHLIGHTS.map(({ value, label }) => (
            <div key={t(label)} className="text-center">
              <p className="text-3xl font-extrabold text-[#1a3a6b]">{value}</p>
              <p className="text-sm font-medium text-[#1a3a6b]/80">{t(label)}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ── Our Services ──────────────────────────────────────────────── */}
      <section className="px-6 py-16 bg-gray-50">
        <div className="mx-auto max-w-7xl">
          <div className="mb-10 text-center">
            <p className="mb-1 text-sm font-semibold uppercase tracking-widest
                          text-[#f4a700]">{t("What We Offer")}</p>
            <h3 className="text-3xl font-bold text-[#1a3a6b]">{t("Our Services")}</h3>
            <div className="mx-auto mt-3 h-1 w-20 rounded bg-[#f4a700]" />
          </div>
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {SERVICES.map(({ icon: Icon, title, desc, to, color, btn }) => (
              <div key={t(title)}
                className={`rounded-xl border-2 p-6 ${color} flex flex-col
                            transition-transform hover:-translate-y-1`}>
                <div className="mb-4 flex h-12 w-12 items-center justify-center
                                rounded-full bg-white shadow">
                  <Icon size={22} />
                </div>
                <h4 className="mb-2 font-bold">{t(title)}</h4>
                <p className="mb-5 flex-1 text-sm opacity-80">{t(desc)}</p>
                <Link to={to}
                  className="flex items-center gap-1 text-sm font-semibold
                             hover:gap-2 transition-all">
                  {t(btn)} <ArrowRight size={14} />
                </Link>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── How it Works ──────────────────────────────────────────────── */}
      <section className="px-6 py-16 bg-white">
        <div className="mx-auto max-w-7xl">
          <div className="mb-10 text-center">
            <p className="mb-1 text-sm font-semibold uppercase tracking-widest
                          text-[#f4a700]">{t("Simple Process")}</p>
            <h3 className="text-3xl font-bold text-[#1a3a6b]">{t("How It Works")}</h3>
            <div className="mx-auto mt-3 h-1 w-20 rounded bg-[#f4a700]" />
          </div>
          <div className="relative grid grid-cols-1 gap-8 md:grid-cols-5">
            {HOW_IT_WORKS.map(({ step, title, desc }, i) => (
              <div key={step} className="relative text-center">
                {/* Connector line */}
                {i < HOW_IT_WORKS.length - 1 && (
                  <div className="absolute top-8 left-1/2 hidden h-0.5 w-full
                                  bg-[#f4a700] md:block" />
                )}
                <div className="relative mx-auto mb-4 flex h-16 w-16 items-center
                                justify-center rounded-full bg-[#1a3a6b] shadow-lg
                                ring-4 ring-white">
                  <span className="text-lg font-extrabold text-[#f4a700]">{step}</span>
                </div>
                <h4 className="mb-2 font-bold text-[#1a3a6b]">{t(title)}</h4>
                <p className="text-sm text-gray-500">{t(desc)}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── CTA Banner ────────────────────────────────────────────────── */}
      <section className="bg-[#1a3a6b] px-6 py-14 text-center text-white">
        <Scale size={48} className="mx-auto mb-4 text-[#f4a700]" />
        <h3 className="mb-3 text-3xl font-extrabold">{t("Get Your Instrument Verified Today")}</h3>
        <p className="mb-8 text-blue-300">{t("Apply online, follow every step by email, and receive a certificate anyone can verify with a QR code.")}</p>
        <div className="flex flex-wrap justify-center gap-4">
          <Link to="/register"
            className="rounded-lg bg-[#f4a700] px-8 py-3.5 font-bold
                       text-[#1a3a6b] hover:bg-[#e09900] transition-colors">{t("Create Free Account")}</Link>
          <Link to="/contact"
            className="flex items-center gap-2 rounded-lg border-2 border-white
                       px-8 py-3.5 font-medium text-white hover:bg-white/10
                       transition-colors">
            <Phone size={16} />{" "}{t("Contact Support")}</Link>
        </div>
      </section>

    </div>
  );
}
