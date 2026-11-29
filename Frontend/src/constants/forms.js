// Text input classes shared by the auth and profile forms
export const inputClass = (hasError) =>
  hasError ? "field-input border-red-400 focus:border-danger focus:ring-red-500/10" : "field-input";
