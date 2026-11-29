import { ShieldCheck, Scale, Users, Award, FileText, CheckCircle } from "lucide-react";

export default function AboutPage() {
  return (
    <div className="bg-gray-50 min-h-screen">
      {/* Page header */}
      <div className="bg-[#1a3a6b] px-6 py-12 text-white text-center">
        <h2 className="text-3xl font-bold mb-2">About MeasureSure</h2>
        <p className="text-blue-300 max-w-2xl mx-auto">
          A Government of India initiative for digital verification of weighing
          and measuring instruments under the Legal Metrology Act, 2009.
        </p>
      </div>

      <div className="mx-auto max-w-6xl px-6 py-14 space-y-14">

        {/* Mission */}
        <section className="grid grid-cols-1 gap-10 lg:grid-cols-2 items-center">
          <div>
            <h3 className="text-2xl font-bold text-[#1a3a6b] mb-4">Our Mission</h3>
            <p className="text-gray-600 leading-relaxed mb-4">
              MeasureSure was established to bring transparency, speed, and
              accessibility to the instrument verification process in India.
              Previously a manual, in-person process, verification is now
              fully digitized — allowing applicants to apply, track, and
              receive certificates from any location.
            </p>
            <p className="text-gray-600 leading-relaxed">
              Our platform ensures that every weighing and measuring instrument
              used in trade and commerce meets the accuracy standards mandated
              by the Legal Metrology Act, protecting consumers and businesses alike.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-4">
            {[
              { icon: ShieldCheck, label: "Legal Compliance",   desc: "All certificates issued under the Legal Metrology Act, 2009" },
              { icon: Scale,       label: "Accurate Standards", desc: "Instruments verified to national and international standards" },
              { icon: Users,       label: "Public Service",     desc: "Serving individuals, businesses and organizations across India" },
              { icon: Award,       label: "Certified Officers", desc: "Verification conducted by trained and authorized inspectors" },
            ].map(({ icon: Icon, label, desc }) => (
              <div key={label} className="rounded-xl bg-white p-5 shadow-sm border border-gray-100">
                <Icon size={24} className="text-[#1a3a6b] mb-2" />
                <h4 className="font-semibold text-[#1a3a6b] text-sm mb-1">{label}</h4>
                <p className="text-xs text-gray-500">{desc}</p>
              </div>
            ))}
          </div>
        </section>

        {/* Legal basis */}
        <section className="rounded-2xl bg-[#1a3a6b] text-white p-10">
          <h3 className="text-2xl font-bold mb-4">Legal Framework</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-sm">
            {[
              { title: "Legal Metrology Act, 2009", desc: "Governs weights, measures, and numeration in trade and commerce across India." },
              { title: "Legal Metrology Rules, 2011", desc: "Detailed regulations for verification procedures, fees, and certification standards." },
              { title: "State Metrology Rules", desc: "State-specific regulations enforced by State Legal Metrology Departments." },
            ].map(({ title, desc }) => (
              <div key={title} className="border border-white/20 rounded-xl p-5">
                <h4 className="font-semibold text-[#f4a700] mb-2">{title}</h4>
                <p className="text-blue-200">{desc}</p>
              </div>
            ))}
          </div>
        </section>

      </div>
    </div>
  );
}
