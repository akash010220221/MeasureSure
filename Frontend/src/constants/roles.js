// Where each role lands after signing in (officer/admin dashboards come later)
export function homePathFor(user) {
  if (!user) return "/";
  return user.role === "applicant" ? "/dashboard" : "/track";
}
