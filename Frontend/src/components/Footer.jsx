import { Link } from "react-router-dom";
import { Scale, Mail, Phone, MapPin, ExternalLink } from "lucide-react";

export default function Footer() {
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
                <p className="font-bold text-white">MeasureSure</p>
                <p className="text-xs text-blue-300">Government of India</p>
              </div>
            </div>
            <p className="text-sm leading-relaxed text-blue-300">
              Official portal for online verification and certification of
              weighing and measuring instruments under the Legal Metrology Act.
            </p>
          </div>

          {/* Col 2 — Quick Links */}
          <div>
            <h4 className="mb-4 border-b border-blue-700 pb-2 text-sm
                           font-semibold uppercase tracking-wider text-white">
              Quick Links
            </h4>
            <ul className="space-y-2 text-sm">
              {[
                { label: "Home",             to: "/" },
                { label: "About the System", to: "/about" },
                { label: "Services",         to: "/services" },
                { label: "Apply for Verification", to: "/submit" },
                { label: "Track Application", to: "/track" },
                { label: "Contact Us",       to: "/contact" },
              ].map(({ label, to }) => (
                <li key={to}>
                  <Link to={to}
                    className="hover:text-[#f4a700] transition-colors">
                    › {label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Col 3 — User Portals */}
          <div>
            <h4 className="mb-4 border-b border-blue-700 pb-2 text-sm
                           font-semibold uppercase tracking-wider text-white">
              User Portals
            </h4>
            <ul className="space-y-2 text-sm">
              {[
                { label: "Applicant Login",  to: "/login" },
                { label: "New Registration", to: "/register" },
                { label: "Officer Login",    to: "/login" },
                { label: "Admin Panel",      to: "/login" },
                { label: "Certificate Verification", to: "/verify-certificate" },
              ].map(({ label, to }) => (
                <li key={label}>
                  <Link to={to}
                    className="hover:text-[#f4a700] transition-colors">
                    › {label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Col 4 — Contact */}
          <div>
            <h4 className="mb-4 border-b border-blue-700 pb-2 text-sm
                           font-semibold uppercase tracking-wider text-white">
              Contact Us
            </h4>
            <ul className="space-y-3 text-sm">
              <li className="flex items-start gap-2">
                <MapPin size={15} className="mt-0.5 shrink-0 text-[#f4a700]" />
                <span>Department of Legal Metrology,<br />
                  Ministry of Consumer Affairs,<br />
                  New Delhi – 110001</span>
              </li>
              <li className="flex items-center gap-2">
                <Phone size={15} className="text-[#f4a700]" />
                <span>1800-XXX-XXXX (Toll Free)</span>
              </li>
              <li className="flex items-center gap-2">
                <Mail size={15} className="text-[#f4a700]" />
                <span>support@measuresure.gov.in</span>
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
            © {new Date().getFullYear()} MeasureSure — Government of India. All Rights Reserved.
          </p>
          <div className="flex flex-wrap gap-4">
            {["Privacy Policy", "Terms of Use", "Disclaimer", "Sitemap",
              "Accessibility"].map((item) => (
              <Link key={item} to="/"
                className="hover:text-[#f4a700] transition-colors">
                {item}
              </Link>
            ))}
          </div>
          <p>
            Last Updated: {new Date().toLocaleDateString("en-IN", {
              day: "2-digit", month: "long", year: "numeric"
            })}
          </p>
        </div>
      </div>
    </footer>
  );
}
