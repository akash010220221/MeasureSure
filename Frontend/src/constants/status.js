import { msg } from "../i18n";

// Mirrors VerificationRequest.STATUS_CHOICES in the Django backend
export const STATUS_COLORS = {
  submitted: "bg-yellow-100 text-yellow-800",
  under_review: "bg-blue-100 text-blue-800",
  inspection_scheduled: "bg-purple-100 text-purple-800",
  approved: "bg-green-100 text-green-800",
  rejected: "bg-red-100 text-red-800",
  withdrawn: "bg-gray-200 text-gray-700",
};

// Statuses after which nothing more happens on a request
export const CLOSED_STATUSES = ["approved", "rejected", "withdrawn"];

export const formatStatus = (status) => status?.replace(/_/g, " ").toUpperCase() ?? "";

// Human labels (translated with t() where shown)
export const STATUS_LABELS = {
  submitted: msg("Submitted"),
  under_review: msg("Under Review"),
  inspection_scheduled: msg("Inspection Scheduled"),
  approved: msg("Approved"),
  rejected: msg("Rejected"),
  withdrawn: msg("Withdrawn"),
};

// Certificate status → badge colour (always shown with its label + icon)
export const CERT_STATUS_COLORS = {
  valid:      "bg-green-100 text-green-800",
  expired:    "bg-amber-100 text-amber-800",
  superseded: "bg-gray-200 text-gray-700",
  revoked:    "bg-red-100 text-red-800",
};

// Fee status → badge colour (shown with its label)
export const FEE_STATUS_COLORS = {
  not_required: "bg-gray-100 text-gray-700",
  unpaid:       "bg-amber-100 text-amber-800",
  submitted:    "bg-blue-100 text-blue-800",
  paid:         "bg-green-100 text-green-800",
  waived:       "bg-green-100 text-green-800",
};
