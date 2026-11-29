import { Link } from "react-router-dom";
import {
  ShieldCheck, FileText, Search, Award, Clock, Users,
  CheckCircle, ArrowRight, Scale, Wrench, BookOpen,
  AlertCircle, Phone
} from "lucide-react";

const SERVICES = [
  {
    icon: FileText,
    title: "Apply for Verification",
    desc: "Submit your instrument verification application online with supporting documents.",
    to: "/submit",
    color: "bg-blue-50 border-blue-200 text-blue-700",
    btn: "Apply Now",
  },
  {
    icon: Search,
    title: "Track Application",
    desc: "Monitor the real-time status of your submitted verification application.",
    to: "/track",
    color: "bg-amber-50 border-amber-200 text-amber-700",
    btn: "Track Now",
  },
  {
    icon: Award,
    title: "Download Certificate",
    desc: "Download your digitally signed verification certificate after approval.",
    to: "/login",
    color: "bg-green-50 border-green-200 text-green-700",
    btn: "Login to Download",
  },
  {
    icon: ShieldCheck,
    title: "Verify Certificate",
    desc: "Verify the authenticity of any issued verification certificate via QR code.",
    to: "/verify-certificate",
    color: "bg-purple-50 border-purple-200 text-purple-700",
    btn: "Verify Now",
  },
];

const STATS = [
  { value: "12,400+", label: "Instruments Verified" },
  { value: "98%",     label: "Approval Rate" },
  { value: "3–5",     label: "Days Processing Time" },
  { value: "24/7",    label: "Online Availability" },
];

const HOW_IT_WORKS = [
  { step: "01", title: "Register & Login",    desc: "Create your applicant account and log in to the portal." },
  { step: "02", title: "Register Instrument", desc: "Add your weighing or measuring instrument details to the system." },
  { step: "03", title: "Submit Application",  desc: "Fill the verification application and upload required documents." },
  { step: "04", title: "Inspection",          desc: "A verification officer reviews and schedules a physical inspection." },
  { step: "05", title: "Get Certificate",     desc: "Download your digitally signed verification certificate online." },
];

const NOTICES = [
  "New circular issued: All commercial weighing scales above 500 kg must be re-verified by March 2025.",
  "Online applications are now accepted for Category III accuracy class instruments.",
  "System maintenance scheduled on 15 Dec 2026, 02:00–04:00 AM IST.",
];

export default function LandingPage() {
  return (
    <div className="bg-white">

      {/* ── Notice ticker ─────────────────────────────────────────────── */}
      <div className="bg-amber-50 border-b border-amber-200 px-4 py-2">
        <div className="mx-auto flex max-w-7xl items-start gap-3">
          <span className="shrink-0 rounded bg-red-600 px-2 py-0.5 text-xs
                           font-bold text-white">NOTICE</span>
          <div className="overflow-hidden text-sm text-amber-900">
            <p className="animate-pulse">
              {NOTICES[0]}
            </p>
          </div>
        </div>
      </div>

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
                <ShieldCheck size={14} />
                Government of India — Certified Platform
              </div>
              <h2 className="mb-6 text-4xl font-extrabold leading-tight lg:text-5xl">
                Online Verification of<br />
                <span className="text-[#f4a700]">Weighing &amp; Measuring</span><br />
                Instruments
              </h2>
              <p className="mb-8 max-w-lg text-lg leading-relaxed text-blue-200">
                Digitized verification and certification under the Legal Metrology
                Act. Apply online, track progress, and receive your certificate —
                all from one secure portal.
              </p>
              <div className="flex flex-wrap gap-4">
                <Link to="/register"
                  className="flex items-center gap-2 rounded-lg bg-[#f4a700]
                             px-7 py-3.5 font-bold text-[#1a3a6b]
                             hover:bg-[#e09900] transition-colors shadow-lg">
                  <FileText size={18} />
                  Apply for Verification
                </Link>
                <Link to="/track"
                  className="flex items-center gap-2 rounded-lg border-2
                             border-white/40 px-7 py-3.5 font-medium text-white
                             hover:border-white hover:bg-white/10 transition-colors">
                  <Search size={18} />
                  Track Application
                </Link>
              </div>
            </div>

            {/* Right — info card */}
            <div className="rounded-2xl bg-white/10 p-8 backdrop-blur-sm
                            border border-white/20">
              <h3 className="mb-5 flex items-center gap-2 text-lg font-semibold">
                <AlertCircle size={20} className="text-[#f4a700]" />
                Instruments Covered
              </h3>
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

      {/* ── Stats bar ─────────────────────────────────────────────────── */}
      <section className="bg-[#f4a700] px-6 py-6">
        <div className="mx-auto grid max-w-7xl grid-cols-2 gap-4 md:grid-cols-4">
          {STATS.map(({ value, label }) => (
            <div key={label} className="text-center">
              <p className="text-3xl font-extrabold text-[#1a3a6b]">{value}</p>
              <p className="text-sm font-medium text-[#1a3a6b]/80">{label}</p>
            </div>
          ))}
        </div>
      </section>

      {/* ── Our Services ──────────────────────────────────────────────── */}
      <section className="px-6 py-16 bg-gray-50">
        <div className="mx-auto max-w-7xl">
          <div className="mb-10 text-center">
            <p className="mb-1 text-sm font-semibold uppercase tracking-widest
                          text-[#f4a700]">What We Offer</p>
            <h3 className="text-3xl font-bold text-[#1a3a6b]">Our Services</h3>
            <div className="mx-auto mt-3 h-1 w-20 rounded bg-[#f4a700]" />
          </div>
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {SERVICES.map(({ icon: Icon, title, desc, to, color, btn }) => (
              <div key={title}
                className={`rounded-xl border-2 p-6 ${color} flex flex-col
                            transition-transform hover:-translate-y-1`}>
                <div className="mb-4 flex h-12 w-12 items-center justify-center
                                rounded-full bg-white shadow">
                  <Icon size={22} />
                </div>
                <h4 className="mb-2 font-bold">{title}</h4>
                <p className="mb-5 flex-1 text-sm opacity-80">{desc}</p>
                <Link to={to}
                  className="flex items-center gap-1 text-sm font-semibold
                             hover:gap-2 transition-all">
                  {btn} <ArrowRight size={14} />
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
                          text-[#f4a700]">Simple Process</p>
            <h3 className="text-3xl font-bold text-[#1a3a6b]">How It Works</h3>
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
                <h4 className="mb-2 font-bold text-[#1a3a6b]">{title}</h4>
                <p className="text-sm text-gray-500">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── Notices section ───────────────────────────────────────────── */}
      <section className="bg-[#f0f4ff] px-6 py-12">
        <div className="mx-auto max-w-7xl">
          <div className="mb-6 flex items-center gap-3">
            <BookOpen size={22} className="text-[#1a3a6b]" />
            <h3 className="text-xl font-bold text-[#1a3a6b]">
              Notices &amp; Circulars
            </h3>
          </div>
          <div className="space-y-3">
            {NOTICES.map((notice, i) => (
              <div key={i}
                className="flex items-start gap-3 rounded-lg bg-white p-4 shadow-sm
                           border-l-4 border-[#1a3a6b]">
                <span className="mt-0.5 shrink-0 rounded bg-red-100 px-2 py-0.5
                                 text-xs font-bold text-red-700">NEW</span>
                <p className="text-sm text-gray-700">{notice}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── CTA Banner ────────────────────────────────────────────────── */}
      <section className="bg-[#1a3a6b] px-6 py-14 text-center text-white">
        <Scale size={48} className="mx-auto mb-4 text-[#f4a700]" />
        <h3 className="mb-3 text-3xl font-extrabold">
          Get Your Instrument Verified Today
        </h3>
        <p className="mb-8 text-blue-300">
          Join thousands of businesses that trust MeasureSure for legal
          compliance and certification.
        </p>
        <div className="flex flex-wrap justify-center gap-4">
          <Link to="/register"
            className="rounded-lg bg-[#f4a700] px-8 py-3.5 font-bold
                       text-[#1a3a6b] hover:bg-[#e09900] transition-colors">
            Create Free Account
          </Link>
          <Link to="/contact"
            className="flex items-center gap-2 rounded-lg border-2 border-white
                       px-8 py-3.5 font-medium text-white hover:bg-white/10
                       transition-colors">
            <Phone size={16} /> Contact Support
          </Link>
        </div>
      </section>

    </div>
  );
}
