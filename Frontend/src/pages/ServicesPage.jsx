import { Link } from "react-router-dom";
import {
  FileText, Search, Award, ShieldCheck, RefreshCw, Upload, IndianRupee, CalendarClock, ArrowRight,
} from "lucide-react";

const SERVICES = [
  {
    icon: FileText, title: "Apply for verification", to: "/submit", cta: "Apply now",
    desc: "Register a weighing or measuring instrument and submit it for initial verification.",
  },
  {
    icon: Upload, title: "Upload documents", to: "/track", cta: "Open my requests",
    desc: "Attach the model approval certificate, purchase invoice and instrument photos (PDF, JPG or PNG).",
  },
  {
    icon: IndianRupee, title: "Pay the fee", to: "/track", cta: "Open my requests",
    desc: "Pay the verification fee by e-challan or bank transfer and enter the reference; an officer confirms it.",
  },
  {
    icon: CalendarClock, title: "Inspection", to: "/track", cta: "Track status",
    desc: "A verification officer inspects the instrument, records test readings and fits a seal if it passes.",
  },
  {
    icon: Search, title: "Track your application", to: "/track", cta: "Track now",
    desc: "Follow every step online with a full timeline; you are emailed whenever the status changes.",
  },
  {
    icon: Award, title: "Download certificate", to: "/dashboard", cta: "Go to dashboard",
    desc: "After approval, download the verification certificate as a PDF with a QR code.",
  },
  {
    icon: RefreshCw, title: "Re-verification", to: "/dashboard", cta: "Go to dashboard",
    desc: "Certificates expire periodically. You get reminders 30 and 7 days before; re-apply in one click.",
  },
  {
    icon: ShieldCheck, title: "Verify a certificate", to: "/verify-certificate", cta: "Verify now",
    desc: "Anyone can check that a certificate is genuine and valid by scanning its QR code or entering its number.",
  },
];

export default function ServicesPage() {
  return (
    <div className="min-h-screen bg-gray-50">
      <div className="bg-[#1a3a6b] px-6 py-12 text-center text-white">
        <h2 className="mb-2 text-3xl font-bold">Services</h2>
        <p className="mx-auto max-w-2xl text-blue-300">
          Everything you need to get a weighing or measuring instrument verified - online.
        </p>
      </div>
      <div className="mx-auto grid max-w-6xl grid-cols-1 gap-6 px-6 py-14 sm:grid-cols-2 lg:grid-cols-4">
        {SERVICES.map(({ icon: Icon, title, desc, to, cta }) => (
          <div key={title} className="flex flex-col rounded-xl border border-gray-100 bg-white p-6 shadow-sm">
            <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-full bg-[#1a3a6b]">
              <Icon size={20} className="text-[#f4a700]" aria-hidden="true" />
            </div>
            <h3 className="mb-2 font-bold text-[#1a3a6b]">{title}</h3>
            <p className="mb-5 flex-1 text-sm text-gray-600">{desc}</p>
            <Link to={to} className="inline-flex items-center gap-1 text-sm font-semibold text-[#1a3a6b] hover:gap-2 hover:underline">
              {cta} <ArrowRight size={14} />
            </Link>
          </div>
        ))}
      </div>
    </div>
  );
}
