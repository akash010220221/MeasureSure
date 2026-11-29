export const isStaffRole = (user) => user?.role === "officer" || user?.role === "admin";

// Where each role lands after signing in
export function homePathFor(user) {
  if (!user) return "/";
  return isStaffRole(user) ? "/officer" : "/dashboard";
}
