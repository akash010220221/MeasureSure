// Mirrors VerificationRequest.STATUS_CHOICES in the Django backend
export const STATUS_COLORS = {
  submitted: "bg-yellow-100 text-yellow-800",
  under_review: "bg-blue-100 text-blue-800",
  inspection_scheduled: "bg-purple-100 text-purple-800",
  approved: "bg-green-100 text-green-800",
  rejected: "bg-red-100 text-red-800",
};

export const formatStatus = (status) => status?.replace(/_/g, " ").toUpperCase() ?? "";

// Certificate status → badge colour (always shown with its label + icon)
export const CERT_STATUS_COLORS = {
  valid:      "bg-green-100 text-green-800",
  expired:    "bg-amber-100 text-amber-800",
  superseded: "bg-gray-200 text-gray-700",
  revoked:    "bg-red-100 text-red-800",
};
