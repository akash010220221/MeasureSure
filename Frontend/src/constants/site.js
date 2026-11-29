// Public contact / organisation details shown in the header, footer and Contact page.
// Set them in Frontend/.env.local (see .env.example). Anything left empty is hidden,
// so the site never shows placeholder phone numbers or addresses.
const env = import.meta.env;

export const SITE = {
  name: "MeasureSure",
  tagline: "Online Verification System for Weighing & Measuring Instruments",
  authority: env.VITE_AUTHORITY_NAME || "Legal Metrology Verification Portal",
  helpline: env.VITE_HELPLINE || "",
  email: env.VITE_SUPPORT_EMAIL || "",
  address: env.VITE_OFFICE_ADDRESS || "",          // use " | " to break lines
  hours: env.VITE_OFFICE_HOURS || "",
};

export const addressLines = () => (SITE.address ? SITE.address.split("|").map((l) => l.trim()) : []);
