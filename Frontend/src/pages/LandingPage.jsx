import { Link } from "react-router-dom";
import {
  ArrowRight, FilePlus2, Activity, Gauge, QrCode, Search, Award, ShieldCheck, UserPlus,
  Upload, ClipboardCheck, Microscope, BadgeCheck, Scale, Weight, Ruler, Beaker, Fuel, Boxes,
  Mail, Languages, FileText, BarChart3, History, Plus, LifeBuoy, Check,
} from "lucide-react";
import { msg, useT } from "../i18n";
import { useAuth } from "../context/AuthContext";
import Reveal from "../components/ui/Reveal";
import HeroVisual from "../components/landing/HeroVisual";

// ── Content (only features that exist in the system) ─────────────────────────
const HIGHLIGHTS = [
  { icon: FilePlus2, title: msg("Online applications"), text: msg("Apply, upload documents and record your fee payment from anywhere.") },
  { icon: Activity, title: msg("Real-time tracking"), text: msg("A full timeline of every step, with an email at each status change.") },
  { icon: Gauge, title: msg("MPE compliance checks"), text: msg("Readings are checked against the maximum permissible error automatically.") },
  { icon: QrCode, title: msg("QR-based certificates"), text: msg("Every certificate carries a QR code anyone can scan to verify it.") },
];

const SERVICES = [
  { icon: FilePlus2, title: msg("Apply for Verification"), to: "/submit", cta: msg("Start an application"),
    desc: msg("Register your instrument, attach documents and submit it for verification.") },
  { icon: Search, title: msg("Track Application"), to: "/track", cta: msg("Track status"),
    desc: msg("See exactly where your application is, including inspection dates and remarks.") },
  { icon: Award, title: msg("Download Certificate"), to: "/dashboard", cta: msg("Go to dashboard"),
    desc: msg("Download your verification certificate as a PDF once it is approved.") },
  { icon: ShieldCheck, title: msg("Verify Certificate"), to: "/verify-certificate", cta: msg("Verify now"),
    desc: msg("Check whether any certificate is genuine and still valid — no sign-in needed.") },
];

const STEPS = [
  { icon: UserPlus, title: msg("Register & apply"), text: msg("Create an account, verify your email and submit your instrument details.") },
  { icon: Upload, title: msg("Documents & fee"), text: msg("Upload the model approval, invoice and photos, and enter your fee payment reference.") },
  { icon: ClipboardCheck, title: msg("Officer review"), text: msg("A verification officer reviews the application and confirms the payment.") },
  { icon: Microscope, title: msg("Inspection"), text: msg("The officer inspects the instrument, records test readings and fits a seal if it passes.") },
  { icon: BadgeCheck, title: msg("Certificate issued"), text: msg("On approval a QR-verifiable certificate is issued and emailed to you.") },
];

const INSTRUMENTS = [
  { icon: Scale, title: msg("Weighing Instrument"), text: msg("Shop scales, platform and industrial weighing machines") },
  { icon: Weight, title: msg("Weight (Standard Mass)"), text: msg("Standard weights used in trade") },
  { icon: Ruler, title: msg("Length Measure"), text: msg("Metre rods, tapes and other length measures") },
  { icon: Beaker, title: msg("Volumetric Measure"), text: msg("Measures of capacity for liquids") },
  { icon: Fuel, title: msg("Fuel Dispenser"), text: msg("Fuel dispensing pumps and nozzles") },
  { icon: Boxes, title: msg("Other"), text: msg("Any other weighing or measuring instrument") },
];

const BENEFITS = [
  { who: msg("For applicants"), items: [
    { icon: FileText, text: msg("Apply online with your instrument's details and documents") },
    { icon: Mail, text: msg("Email updates at every step, plus reminders before a certificate expires") },
    { icon: Languages, text: msg("Use the portal and receive emails in English or Hindi") },
    { icon: Award, text: msg("Download your certificate and re-apply for re-verification in one click") },
  ] },
  { who: msg("For officers"), items: [
    { icon: ClipboardCheck, text: msg("A shared desk with queues, search and assignment") },
    { icon: Gauge, text: msg("Automatic MPE calculation for weighing instruments (OIML R 76)") },
    { icon: History, text: msg("A complete audit trail of every status change and assignment") },
    { icon: BarChart3, text: msg("Analytics and CSV exports for reporting") },
  ] },
];

const FAQ = [
  { q: msg("Who can apply for verification?"),
    a: msg("Anyone who owns or uses a weighing or measuring instrument in trade can register as an applicant and apply online.") },
  { q: msg("Which documents should I upload?"),
    a: msg("Typically the model approval certificate, the purchase invoice and a photo of the instrument. PDF, JPG or PNG files up to 5 MB each are accepted.") },
  { q: msg("How do I pay the verification fee?"),
    a: msg("Pay through the challan or bank transfer described on your request page, then enter the challan / UTR number. An officer confirms it before the inspection is scheduled.") },
  { q: msg("How long is a certificate valid?"),
    a: msg("For the period set by the department — 12 months by default. You receive email reminders 30 and 7 days before it expires.") },
  { q: msg("How can someone check that my certificate is genuine?"),
    a: msg("They can scan the QR code on the certificate, or enter its number together with the instrument's serial number on the Verify Certificate page.") },
  { q: msg("Can I use the portal in Hindi?"),
    a: msg("Yes. Switch between English and Hindi at the top of the page; your emails follow the language saved in your profile.") },
];

// ── Small building blocks ────────────────────────────────────────────────────
function SectionHeading({ eyebrow, title, subtitle, align = "center" }) {
  const { t } = useT();
  const center = align === "center";
  return (
    <Reveal className={`${center ? "mx-auto text-center" : ""} max-w-2xl`}>
      <p className={`eyebrow ${center ? "justify-center" : ""}`}>{t(eyebrow)}</p>
      <h2 className="mt-3 text-3xl font-bold tracking-tight text-ink sm:text-[2.1rem]">{t(title)}</h2>
      {subtitle && <p className="mt-3 text-base leading-relaxed text-muted">{t(subtitle)}</p>}
    </Reveal>
  );
}

export default function LandingPage() {
  const { t } = useT();
  const { user } = useAuth();
  const applyTo = user ? "/submit" : "/register";

  return (
    <div className="overflow-hidden">
      {/* ── Hero ───────────────────────────────────────────────────────── */}
      <section className="relative">
        <div className="bg-grid pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_70%_60%_at_50%_0%,black,transparent)]" aria-hidden="true" />
        <div className="pointer-events-none absolute -top-40 left-1/2 h-[32rem] w-[60rem] -translate-x-1/2 rounded-full bg-[radial-gradient(closest-side,rgba(37,99,235,0.10),transparent)]" aria-hidden="true" />

        <div className="container-app relative grid items-center gap-16 pb-24 pt-14 lg:grid-cols-[1.05fr_1fr] lg:pb-28 lg:pt-20">
          <div>
            <p className="inline-flex animate-fade-up items-center gap-2 rounded-full border border-line bg-surface px-3 py-1 text-xs font-medium text-muted shadow-xs">
              <span className="h-1.5 w-1.5 rounded-full bg-accent" aria-hidden="true" />
              {t("Legal Metrology · Online Verification")}
            </p>
            <h1 className="mt-6 animate-fade-up font-display text-4xl font-extrabold leading-[1.08] tracking-tight text-ink [animation-delay:60ms] sm:text-5xl lg:text-[3.4rem]">
              {t("Precision verified.")}<br />
              <span className="text-pan bg-gradient-to-r from-primary via-indigo-500 to-primary bg-clip-text text-transparent">{t("Trust delivered.")}</span>
            </h1>
            <p className="mt-6 max-w-xl animate-fade-up text-lg leading-relaxed text-muted [animation-delay:120ms]">
              {t("Apply for the verification of weighing and measuring instruments, follow every step online, and receive a certificate anyone can verify with a QR code.")}
            </p>
            <div className="mt-8 flex animate-fade-up flex-wrap gap-3 [animation-delay:180ms]">
              <Link to={applyTo} className="btn btn-primary btn-lg">
                {t("Apply for Verification")} <ArrowRight size={18} />
              </Link>
              <Link to="/track" className="btn btn-secondary btn-lg">
                <Search size={18} /> {t("Track Application")}
              </Link>
            </div>
            <ul className="mt-10 flex animate-fade-up flex-wrap gap-x-6 gap-y-3 text-sm text-muted [animation-delay:240ms]">
              {[t("Email updates at every step"), t("MPE checked automatically"), t("QR-verifiable certificates")].map((x) => (
                <li key={x} className="inline-flex items-center gap-2">
                  <span className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-50 text-success"><Check size={12} strokeWidth={3} /></span>
                  {x}
                </li>
              ))}
            </ul>
          </div>

          <div className="animate-fade-up [animation-delay:200ms]">
            <HeroVisual />
            <p className="mt-16 text-center text-xs text-subtle">{t("Illustration — example certificate and reading")}</p>
          </div>
        </div>
      </section>

      {/* ── Highlights ─────────────────────────────────────────────────── */}
      <section aria-label={t("Platform highlights")} className="border-y border-line bg-surface">
        <div className="container-app grid grid-cols-1 divide-y divide-line sm:grid-cols-2 sm:divide-y-0 lg:grid-cols-4 lg:divide-x">
          {HIGHLIGHTS.map(({ icon: Icon, title, text }, i) => (
            <Reveal key={title} delay={i * 70} className="group flex gap-4 px-2 py-7 lg:px-7">
              <span className="icon-pop flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary-soft text-primary group-hover:bg-primary group-hover:text-white">
                <Icon size={20} aria-hidden="true" />
              </span>
              <div>
                <h3 className="text-[0.95rem] font-semibold text-ink">{t(title)}</h3>
                <p className="mt-1 text-sm leading-relaxed text-muted">{t(text)}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ── Services ───────────────────────────────────────────────────── */}
      <section className="container-app py-24">
        <SectionHeading eyebrow={msg("Services")} title={msg("Everything in one portal")}
          subtitle={msg("From the first application to a verifiable certificate — without visiting an office to submit paperwork.")} />
        <div className="mt-14 grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {SERVICES.map(({ icon: Icon, title, desc, to, cta }, i) => (
            <Reveal key={title} delay={i * 80}>
              <Link to={to} className="card card-hover spotlight group flex h-full flex-col p-6">
                <span className="flex h-11 w-11 items-center justify-center icon-pop rounded-xl border border-line bg-canvas text-ink group-hover:border-primary/30 group-hover:bg-primary-soft group-hover:text-primary">
                  <Icon size={20} aria-hidden="true" />
                </span>
                <h3 className="mt-5 text-base font-semibold text-ink">{t(title)}</h3>
                <p className="mt-2 flex-1 text-sm leading-relaxed text-muted">{t(desc)}</p>
                <span className="mt-5 inline-flex items-center gap-1.5 text-sm font-semibold text-primary">
                  {t(cta)} <ArrowRight size={15} className="transition-transform group-hover:translate-x-1" />
                </span>
              </Link>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ── How it works ───────────────────────────────────────────────── */}
      <section className="relative border-y border-line bg-surface py-24">
        <div className="container-app">
          <SectionHeading eyebrow={msg("How it works")} title={msg("Five steps from application to certificate")}
            subtitle={msg("The same workflow officers follow inside the system.")} />
          <ol className="relative mt-16 grid grid-cols-1 gap-10 md:grid-cols-5 md:gap-6">
            <Reveal className="reveal-line absolute left-[10%] right-[10%] top-6 hidden h-px bg-gradient-to-r from-line via-primary/40 to-line md:block" aria-hidden="true" />
            {STEPS.map(({ icon: Icon, title, text }, i) => (
              <Reveal as="li" key={title} delay={i * 90} className="group relative flex gap-4 md:flex-col md:items-center md:text-center">
                <span className="icon-pop relative z-10 flex h-12 w-12 shrink-0 items-center justify-center rounded-full border border-line bg-surface text-primary shadow-card group-hover:border-primary/40 group-hover:shadow-raised">
                  <Icon size={20} aria-hidden="true" />
                  <span className="absolute -right-1 -top-1 flex h-5 w-5 items-center justify-center rounded-full bg-ink text-[0.65rem] font-semibold text-white">{i + 1}</span>
                </span>
                <div>
                  <h3 className="text-[0.95rem] font-semibold text-ink md:mt-4">{t(title)}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-muted">{t(text)}</p>
                </div>
              </Reveal>
            ))}
          </ol>
        </div>
      </section>

      {/* ── Instruments covered ────────────────────────────────────────── */}
      <section className="container-app py-24">
        <SectionHeading eyebrow={msg("Instruments covered")} title={msg("Built for the instruments used in trade")}
          subtitle={msg("Choose the category when you apply; weighing instruments also record their accuracy class and capacity.")} />
        <div className="mt-14 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {INSTRUMENTS.map(({ icon: Icon, title, text }, i) => (
            <Reveal key={title} delay={(i % 3) * 70}>
              <div className="card card-hover spotlight spotlight-gold group flex items-center gap-4 p-5">
                <span className="icon-pop flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-ink text-accent group-hover:shadow-[0_0_0_4px_rgb(212_168_83/0.18)]">
                  <Icon size={22} aria-hidden="true" />
                </span>
                <div>
                  <h3 className="text-[0.95rem] font-semibold text-ink">{t(title)}</h3>
                  <p className="mt-0.5 text-sm text-muted">{t(text)}</p>
                </div>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ── Benefits ───────────────────────────────────────────────────── */}
      <section className="border-y border-line bg-surface py-24">
        <div className="container-app">
          <SectionHeading eyebrow={msg("Benefits")} title={msg("Designed for both sides of the counter")} />
          <div className="mt-14 grid grid-cols-1 gap-6 lg:grid-cols-2">
            {BENEFITS.map(({ who, items }, i) => (
              <Reveal key={who} delay={i * 100} className="card p-7">
                <h3 className="text-lg font-semibold text-ink">{t(who)}</h3>
                <ul className="mt-5 space-y-4">
                  {items.map(({ icon: Icon, text }) => (
                    <li key={text} className="group -mx-2 flex gap-3 rounded-lg px-2 py-1 transition-colors hover:bg-canvas">
                      <span className="icon-pop flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary-soft text-primary">
                        <Icon size={16} aria-hidden="true" />
                      </span>
                      <span className="pt-1 text-sm leading-relaxed text-ink">{t(text)}</span>
                    </li>
                  ))}
                </ul>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* ── Legal metrology ────────────────────────────────────────────── */}
      <section className="container-app py-24">
        <div className="grid items-start gap-12 lg:grid-cols-[1fr_1.2fr]">
          <SectionHeading align="left" eyebrow={msg("Legal metrology")} title={msg("Why verification matters")}
            subtitle={msg("Weighing and measuring instruments used in trade must be verified periodically so that buyers and sellers can trust every reading.")} />
          <Reveal className="grid gap-4 sm:grid-cols-2">
            {[
              [msg("Legal Metrology Act, 2009"), msg("Governs weights, measures, and numeration in trade and commerce across India.")],
              [msg("Legal Metrology Rules, 2011"), msg("Detailed regulations for verification procedures, fees, and certification standards.")],
              [msg("OIML R 76"), msg("International recommendation used here for the maximum permissible errors of weighing instruments.")],
              [msg("State Metrology Rules"), msg("State-specific regulations enforced by State Legal Metrology Departments.")],
            ].map(([title, text]) => (
              <div key={title} className="card-hover spotlight rounded-xl border border-line bg-surface p-5">
                <p className="text-sm font-semibold text-ink">{t(title)}</p>
                <p className="mt-1.5 text-sm leading-relaxed text-muted">{t(text)}</p>
              </div>
            ))}
            <p className="text-xs leading-relaxed text-subtle sm:col-span-2">
              {t("Fees, validity periods and tolerances can differ by state; always follow your Legal Metrology department's current rules.")}
            </p>
          </Reveal>
        </div>
      </section>

      {/* ── FAQ ────────────────────────────────────────────────────────── */}
      <section className="border-t border-line bg-surface py-24">
        <div className="container-app grid gap-12 lg:grid-cols-[1fr_1.6fr]">
          <div>
            <SectionHeading align="left" eyebrow={msg("FAQ")} title={msg("Frequently asked questions")} />
            <Reveal className="mt-8 rounded-xl border border-line bg-canvas p-5">
              <div className="flex items-center gap-3">
                <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-ink text-accent"><LifeBuoy size={18} aria-hidden="true" /></span>
                <p className="text-sm font-semibold text-ink">{t("Help and support")}</p>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-muted">
                {t("Can't find your answer? Send us a message and include your request ID if you have one.")}
              </p>
              <Link to="/contact" className="btn btn-secondary btn-sm mt-4">{t("Contact Us")}</Link>
            </Reveal>
          </div>
          <Reveal className="divide-y divide-line rounded-xl border border-line bg-surface">
            {FAQ.map(({ q, a }) => (
              <details key={q} className="group p-5 [&_summary::-webkit-details-marker]:hidden">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-4 rounded-md text-[0.95rem] font-semibold text-ink transition-colors hover:text-primary">
                  {t(q)}
                  <Plus size={18} className="shrink-0 text-muted transition-transform duration-200 group-open:rotate-45" aria-hidden="true" />
                </summary>
                <p className="faq-body mt-3 text-sm leading-relaxed text-muted">{t(a)}</p>
              </details>
            ))}
          </Reveal>
        </div>
      </section>

      {/* ── Final CTA ──────────────────────────────────────────────────── */}
      <section className="container-app pb-24 pt-4">
        <Reveal className="spotlight spotlight-gold relative overflow-hidden rounded-2xl bg-ink px-6 py-14 text-center sm:px-12">
          <div className="bg-grid-dark pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_at_center,black,transparent_75%)]" aria-hidden="true" />
          <div className="pointer-events-none absolute -bottom-24 left-1/2 h-64 w-[40rem] -translate-x-1/2 rounded-full bg-[radial-gradient(closest-side,rgba(212,168,83,0.25),transparent)]" aria-hidden="true" />
          <div className="relative">
            <h2 className="mx-auto max-w-2xl text-3xl font-bold tracking-tight text-white sm:text-4xl">
              {t("Get your instrument verified")}
            </h2>
            <p className="mx-auto mt-4 max-w-xl text-base text-slate-300">
              {t("Create a free account, submit your application and follow it to a verifiable certificate.")}
            </p>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <Link to={applyTo} className="btn btn-lg bg-white text-ink hover:bg-slate-100">
                {user ? t("Apply for Verification") : t("Create Free Account")} <ArrowRight size={18} />
              </Link>
              <Link to="/verify-certificate" className="btn btn-lg border border-white/20 text-white hover:bg-white/10">
                <ShieldCheck size={18} /> {t("Verify a certificate")}
              </Link>
            </div>
          </div>
        </Reveal>
      </section>
    </div>
  );
}
