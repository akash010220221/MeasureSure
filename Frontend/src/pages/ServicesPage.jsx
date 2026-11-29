import { Link } from "react-router-dom";
import {
  FileText, Search, Award, ShieldCheck, RefreshCw, Upload, IndianRupee, CalendarClock, ArrowRight,
} from "lucide-react";
import { useT, msg } from "../i18n";

const SERVICES = [
  {
    icon: FileText, title: msg("Apply for verification"), to: "/submit", cta: msg("Apply now"),
    desc: msg("Register a weighing or measuring instrument and submit it for initial verification."),
  },
  {
    icon: Upload, title: msg("Upload documents"), to: "/track", cta: msg("Open my requests"),
    desc: msg("Attach the model approval certificate, purchase invoice and instrument photos (PDF, JPG or PNG)."),
  },
  {
    icon: IndianRupee, title: msg("Pay the fee"), to: "/track", cta: msg("Open my requests"),
    desc: msg("Pay the verification fee by e-challan or bank transfer and enter the reference; an officer confirms it."),
  },
  {
    icon: CalendarClock, title: msg("Inspection"), to: "/track", cta: msg("Track status"),
    desc: msg("A verification officer inspects the instrument, records test readings and fits a seal if it passes."),
  },
  {
    icon: Search, title: msg("Track your application"), to: "/track", cta: msg("Track now"),
    desc: msg("Follow every step online with a full timeline; you are emailed whenever the status changes."),
  },
  {
    icon: Award, title: msg("Download certificate"), to: "/dashboard", cta: msg("Go to dashboard"),
    desc: msg("After approval, download the verification certificate as a PDF with a QR code."),
  },
  {
    icon: RefreshCw, title: msg("Re-verification"), to: "/dashboard", cta: msg("Go to dashboard"),
    desc: msg("Certificates expire periodically. You get reminders 30 and 7 days before; re-apply in one click."),
  },
  {
    icon: ShieldCheck, title: msg("Verify a certificate"), to: "/verify-certificate", cta: msg("Verify now"),
    desc: msg("Anyone can check that a certificate is genuine and valid by scanning its QR code or entering its number."),
  },
];

export default function ServicesPage() {
  const { t } = useT();
  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-[#1a3a6b] px-6 py-12 text-center text-white">
        <h2 className="mb-2 text-3xl font-bold">{t("Services")}</h2>
        <p className="mx-auto max-w-2xl text-blue-300">{t("Everything you need to get a weighing or measuring instrument verified - online.")}</p>
      </div>
      <div className="mx-auto grid max-w-6xl grid-cols-1 gap-6 px-6 py-14 sm:grid-cols-2 lg:grid-cols-4">
        {SERVICES.map(({ icon: Icon, title, desc, to, cta }) => (
          <div key={t(title)} className="flex flex-col rounded-xl border border-gray-100 bg-white p-6 shadow-sm">
            <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-full bg-[#1a3a6b]">
              <Icon size={20} className="text-[#f4a700]" aria-hidden="true" />
            </div>
            <h3 className="mb-2 font-bold text-[#1a3a6b]">{t(title)}</h3>
            <p className="mb-5 flex-1 text-sm text-gray-600">{t(desc)}</p>
            <Link to={to} className="inline-flex items-center gap-1 text-sm font-semibold text-[#1a3a6b] hover:gap-2 hover:underline">
              {t(cta)} <ArrowRight size={14} />
            </Link>
          </div>
        ))}
      </div>
    </div>
  );
}
