// Mirrors the choices on instruments.models.Instrument in the Django backend
export const CATEGORIES = [
  { value: "weighing",       label: "Weighing Instrument" },
  { value: "weight",         label: "Weight (Standard Mass)" },
  { value: "length",         label: "Length Measure" },
  { value: "volume",         label: "Volumetric Measure" },
  { value: "fuel_dispenser", label: "Fuel Dispenser" },
  { value: "other",          label: "Other" },
];

export const ACCURACY_CLASSES = [
  { value: "I",    label: "Class I (Special)" },
  { value: "II",   label: "Class II (High)" },
  { value: "III",  label: "Class III (Medium)" },
  { value: "IIII", label: "Class IIII (Ordinary)" },
];

export const UNITS = ["mg", "g", "kg", "t", "mL", "L", "mm", "cm", "m"];

// Accuracy class only applies to weighing instruments
export const hasAccuracyClass = (category) => category === "weighing";
