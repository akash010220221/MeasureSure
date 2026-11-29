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

// "Max 150 kg, Min 0.4 kg, e = 0.02 kg" — drops trailing zeros from Decimal strings
export function formatCapacity({ max_capacity, min_capacity, scale_interval, unit }) {
  const n = (v) => Number(v).toString();
  const u = unit ? ` ${unit}` : "";
  return [
    max_capacity && `Max ${n(max_capacity)}${u}`,
    min_capacity && `Min ${n(min_capacity)}${u}`,
    scale_interval && `e = ${n(scale_interval)}${u}`,
  ].filter(Boolean).join(", ");
}
