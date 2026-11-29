import { Link } from "react-router-dom";
import { Scale, Mail, Phone, MapPin } from "lucide-react";
import { SITE, addressLines } from "../constants/site";
import { useT } from "../i18n";

export default function Footer() {
  const { t } = useT();
  return (
    <footer className="bg-[#0d2240] text-blue-200">

      {/* ── Main footer content ───────────────────────────────────────── */}
      <div className="mx-auto max-w-7xl px-6 py-12">
        <div className="grid grid-cols-1 gap-10 md:grid-cols-4">

          {/* Col 1 — Brand */}
          <div className="md:col-span-1">
            <div className="mb-4 flex items-center gap-3">
              <div className="flex h-12 w-12 items-center justify-center
                              rounded-full bg-[#f4a700]">
                <Scale size={22} className="text-[#1a3a6b]" />
              </div>
              <div>
                <p className="font-bold text-white">{t("MeasureSure")}</p>
                <p className="text-xs text-blue-300">{SITE.authority}</p>
              </div>
            </div>
            <p className="text-sm leading-relaxed text-blue-300">{t("Official portal for online verification and certification of weighing and measuring instruments under the Legal Metrology Act.")}</p>
          </div>

          {/* Col 2 — Quick Links */}
          <div>
            <h4 className="mb-4 border-b border-blue-700 pb-2 text-sm
                           font-semibold uppercase tracking-wider text-white">{t("Quick Links")}</h4>
            <ul className="space-y-2 text-sm">
              {[
                { label: t("Home"),             to: "/" },
                { label: t("About the System"), to: "/about" },
                { label: t("Services"),         to: "/services" },
                { label: t("Apply for Verification"), to: "/submit" },
                { label: t("Track Application"), to: "/track" },
                { label: t("Contact Us"),       to: "/contact" },
              ].map(({ label, to }) => (
                <li key={to}>
                  <Link to={to}
                    className="hover:text-[#f4a700] transition-colors">
                    › {t(label)}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Col 3 — User Portals */}
          <div>
            <h4 className="mb-4 border-b border-blue-700 pb-2 text-sm
                           font-semibold uppercase tracking-wider text-white">{t("User Portals")}</h4>
            <ul className="space-y-2 text-sm">
              {[
                { label: t("Applicant Login"),  to: "/login" },
                { label: t("New Registration"), to: "/register" },
                { label: t("Officer Login"),    to: "/login" },
                { label: t("Admin Panel"),      to: "/login" },
                { label: t("Certificate Verification"), to: "/verify-certificate" },
              ].map(({ label, to }) => (
                <li key={t(label)}>
                  <Link to={to}
                    className="hover:text-[#f4a700] transition-colors">
                    › {t(label)}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Col 4 — Contact */}
          <div>
            <h4 className="mb-4 border-b border-blue-700 pb-2 text-sm
                           font-semibold uppercase tracking-wider text-white">{t("Contact Us")}</h4>
            <ul className="space-y-3 text-sm">
              {SITE.address && (
                <li className="flex items-start gap-2">
                  <MapPin size={15} className="mt-0.5 shrink-0 text-[#f4a700]" />
                  <span>{addressLines().map((l) => <span key={l} className="block">{l}</span>)}</span>
                </li>
              )}
              {SITE.helpline && (
                <li className="flex items-center gap-2">
                  <Phone size={15} className="text-[#f4a700]" /><span>{SITE.helpline}</span>
                </li>
              )}
              {SITE.email && (
                <li className="flex items-center gap-2">
                  <Mail size={15} className="text-[#f4a700]" /><span className="break-all">{SITE.email}</span>
                </li>
              )}
              <li>
                <Link to="/contact" className="text-[#f4a700] hover:underline">{t("Send us a message")}</Link>
              </li>
            </ul>
          </div>
        </div>
      </div>

      {/* ── Bottom bar ────────────────────────────────────────────────── */}
      <div className="border-t border-blue-800 bg-[#091929] px-6 py-4">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center
                        justify-between gap-2 text-xs text-blue-400">
          <p>
            © {new Date().getFullYear()}{" "}{t("MeasureSure. All rights reserved.")}</p>
          <div className="flex flex-wrap gap-4">
            {["Privacy Policy", "Terms of Use", "Disclaimer", "Sitemap",
              "Accessibility"].map((item) => (
              <Link key={item} to="/"
                className="hover:text-[#f4a700] transition-colors">
                {item}
              </Link>
            ))}
          </div>
          <p>{t("Last Updated:")}{" "}{new Date().toLocaleDateString("en-IN", {
              day: "2-digit", month: "long", year: "numeric"
            })}
          </p>
        </div>
      </div>
    </footer>
  );
}
