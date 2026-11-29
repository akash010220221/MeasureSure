// Text input classes shared by the auth and profile forms
export const inputClass = (hasError) =>
  "w-full rounded-lg border px-4 py-2.5 text-gray-800 focus:outline-none focus:ring-2 " +
  (hasError
    ? "border-red-400 focus:border-red-500 focus:ring-red-500/20"
    : "border-gray-300 focus:border-[#1a3a6b] focus:ring-[#1a3a6b]/20");
