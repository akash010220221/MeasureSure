import { Mail, Phone, MapPin, Clock, Send } from "lucide-react";

export default function ContactPage() {
  return (
    <div className="bg-gray-50 min-h-screen">
      {/* Page header */}
      <div className="bg-[#1a3a6b] px-6 py-12 text-white text-center">
        <h2 className="text-3xl font-bold mb-2">Contact Us</h2>
        <p className="text-blue-300">We're here to help. Reach out to our support team.</p>
      </div>

      <div className="mx-auto max-w-6xl px-6 py-14 grid grid-cols-1 gap-10 lg:grid-cols-3">

        {/* Info cards */}
        <div className="space-y-6">
          {[
            { icon: Phone, title: "Helpline", lines: ["1800-XXX-XXXX (Toll Free)", "Monday – Friday, 9 AM – 5 PM"] },
            { icon: Mail,  title: "Email Support", lines: ["support@measuresure.gov.in", "Response within 2 business days"] },
            { icon: MapPin, title: "Office Address", lines: ["Department of Legal Metrology", "Ministry of Consumer Affairs", "Krishi Bhavan, New Delhi – 110001"] },
            { icon: Clock, title: "Working Hours", lines: ["Mon – Fri: 9:00 AM – 5:30 PM", "Sat – Sun: Closed"] },
          ].map(({ icon: Icon, title, lines }) => (
            <div key={title}
              className="rounded-xl bg-white p-5 shadow-sm border border-gray-100
                         flex items-start gap-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center
                              rounded-full bg-[#1a3a6b]">
                <Icon size={18} className="text-[#f4a700]" />
              </div>
              <div>
                <h4 className="font-semibold text-[#1a3a6b] mb-1">{title}</h4>
                {lines.map((l) => <p key={l} className="text-sm text-gray-600">{l}</p>)}
              </div>
            </div>
          ))}
        </div>

        {/* Contact form */}
        <div className="lg:col-span-2 rounded-2xl bg-white p-8 shadow border border-gray-100">
          <h3 className="text-xl font-bold text-[#1a3a6b] mb-6">Send us a Message</h3>
          <form className="space-y-5">
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-gray-700">Your Name</label>
                <input placeholder="Full name"
                  className="w-full rounded-lg border border-gray-300 px-4 py-2.5
                             focus:border-[#1a3a6b] focus:outline-none focus:ring-2
                             focus:ring-[#1a3a6b]/20 text-gray-800" />
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-gray-700">Email</label>
                <input type="email" placeholder="you@example.com"
                  className="w-full rounded-lg border border-gray-300 px-4 py-2.5
                             focus:border-[#1a3a6b] focus:outline-none focus:ring-2
                             focus:ring-[#1a3a6b]/20 text-gray-800" />
              </div>
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700">Subject</label>
              <input placeholder="e.g. Certificate not received"
                className="w-full rounded-lg border border-gray-300 px-4 py-2.5
                           focus:border-[#1a3a6b] focus:outline-none focus:ring-2
                           focus:ring-[#1a3a6b]/20 text-gray-800" />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700">Application ID (if applicable)</label>
              <input placeholder="e.g. VR-001"
                className="w-full rounded-lg border border-gray-300 px-4 py-2.5
                           focus:border-[#1a3a6b] focus:outline-none focus:ring-2
                           focus:ring-[#1a3a6b]/20 text-gray-800" />
            </div>
            <div>
              <label className="mb-1.5 block text-sm font-medium text-gray-700">Message</label>
              <textarea rows={5} placeholder="Describe your issue or query..."
                className="w-full rounded-lg border border-gray-300 px-4 py-2.5
                           focus:border-[#1a3a6b] focus:outline-none focus:ring-2
                           focus:ring-[#1a3a6b]/20 text-gray-800 resize-none" />
            </div>
            <button type="submit"
              className="flex items-center gap-2 rounded-lg bg-[#1a3a6b] px-8
                         py-3 font-semibold text-white hover:bg-[#152f58] transition-colors">
              <Send size={16} /> Send Message
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
