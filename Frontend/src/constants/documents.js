import { msg } from "../i18n";
// Mirrors RequestDocument.DocType in the Django backend
export const DOC_TYPES = [
  { value: "model_approval", label: msg("Model approval certificate") },
  { value: "invoice",        label: msg("Purchase invoice") },
  { value: "photo",          label: msg("Instrument photo") },
  { value: "previous_cert",  label: msg("Previous verification certificate") },
  { value: "inspection",     label: msg("Inspection photo / report") },
  { value: "other",          label: msg("Other") },
];

