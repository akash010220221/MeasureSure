import { Link } from "react-router-dom";
import { Mail, Phone, MapPin, Clock } from "lucide-react";
import { SITE, addressLines } from "../constants/site";
import { msg, useT } from "../i18n";
import Logo from "./ui/Logo";

const COLUMNS = [
  {
    title: msg("Services"),
    links: [
      { label: msg("Apply for Verification"), to: "/submit" },
      { label: msg("Track Application"), to: "/track" },
      { label: msg("Verify Certificate"), to: "/verify-certificate" },
      { label: msg("Services"), to: "/services" },
    ],
  },
  {
    title: msg("Account"),
    links: [
      { label: msg("Sign In"), to: "/login" },
      { label: msg("New Registration"), to: "/register" },
      { label: msg("Forgot Password?"), to: "/forgot-password" },
      { label: msg("My Profile"), to: "/profile" },
    ],
  },
  {
    title: msg("About"),
    links: [
      { label: msg("About the System"), to: "/about" },
      { label: msg("Contact Us"), to: "/contact" },
    ],
  },
];

export default function Footer() {
  const { t } = useT();
  const contact = [
    SITE.address && { icon: MapPin, text: addressLines().join(", ") },
    SITE.helpline && { icon: Phone, text: SITE.helpline },
    SITE.email && { icon: Mail, text: SITE.email },
    SITE.hours && { icon: Clock, text: SITE.hours },
  ].filter(Boolean);

  return (
    <footer className="relative overflow-hidden bg-ink text-slate-400">
      <div className="bg-grid-dark pointer-events-none absolute inset-0 opacity-60 [mask-image:linear-gradient(to_bottom,black,transparent_70%)]" aria-hidden="true" />
      <div className="container-app relative grid grid-cols-1 gap-10 py-14 md:grid-cols-12">
        <div className="md:col-span-4">
          <Logo tone="light" />
          <p className="mt-4 max-w-sm text-sm leading-relaxed">
            {t("Online verification and certification of weighing and measuring instruments, built around the Legal Metrology Act.")}
          </p>
          <p className="mt-2 text-xs text-slate-500">{SITE.authority}</p>
        </div>

        {COLUMNS.map((col) => (
          <div key={col.title} className="md:col-span-2">
            <h2 className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-200">{t(col.title)}</h2>
            <ul className="mt-4 space-y-2.5 text-sm">
              {col.links.map((l) => (
                <li key={l.to + l.label}>
                  <Link to={l.to} className="transition-colors hover:text-white">{t(l.label)}</Link>
                </li>
              ))}
            </ul>
          </div>
        ))}

        <div className="md:col-span-2">
          <h2 className="text-xs font-semibold uppercase tracking-[0.14em] text-slate-200">{t("Contact")}</h2>
          <ul className="mt-4 space-y-2.5 text-sm">
            {contact.map(({ icon: Icon, text }) => (
              <li key={text} className="flex items-start gap-2">
                <Icon size={15} className="mt-0.5 shrink-0 text-accent" aria-hidden="true" />
                <span className="break-words">{text}</span>
              </li>
            ))}
            <li>
              <Link to="/contact" className="text-accent transition-colors hover:text-white">{t("Send us a message")}</Link>
            </li>
          </ul>
        </div>
      </div>

      <div className="relative border-t border-white/10">
        <div className="container-app flex flex-col items-center justify-between gap-2 py-5 text-xs sm:flex-row">
          <p>© {new Date().getFullYear()} {t("MeasureSure. All rights reserved.")}</p>
          <p className="text-slate-500">{t("Built for the Legal Metrology Act, 2009 workflow")}</p>
        </div>
      </div>
    </footer>
  );
}
