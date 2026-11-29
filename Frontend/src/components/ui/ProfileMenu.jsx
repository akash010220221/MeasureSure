import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ChevronDown, LayoutDashboard, LogOut, UserRound } from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useT } from "../../i18n";
import { homePathFor } from "../../constants/roles";

function initialsOf(user) {
  const parts = [user.first_name, user.last_name].filter(Boolean);
  const src = parts.length ? parts : [user.username || user.email || "?"];
  return src.map((p) => p[0]).join("").slice(0, 2).toUpperCase();
}

export function Avatar({ user, size = "h-8 w-8 text-xs" }) {
  return (
    <span className={`inline-flex shrink-0 items-center justify-center rounded-full bg-ink font-semibold text-white ring-2 ring-white ${size}`}
      aria-hidden="true">
      {initialsOf(user)}
    </span>
  );
}

/** Avatar button with a dropdown: who you are, your workspace, profile, sign out. */
export default function ProfileMenu({ align = "right" }) {
  const { t } = useT();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);
  const ref = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const onDoc = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false); };
    const onKey = (e) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", onDoc);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDoc);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  if (!user) return null;
  const name = [user.first_name, user.last_name].filter(Boolean).join(" ") || user.username;
  const signOut = async () => {
    setOpen(false);
    await logout();
    navigate("/");
  };

  return (
    <div ref={ref} className="relative">
      <button type="button" onClick={() => setOpen((o) => !o)} aria-haspopup="menu" aria-expanded={open}
        className="flex items-center gap-2 rounded-full border border-line bg-surface py-1 pl-1 pr-2.5 text-sm shadow-xs transition hover:border-line-strong">
        <Avatar user={user} size="h-7 w-7 text-[0.7rem]" />
        <span className="hidden max-w-[9rem] truncate font-medium text-ink sm:block">{user.first_name || user.username}</span>
        <ChevronDown size={14} className={`text-muted transition-transform ${open ? "rotate-180" : ""}`} />
      </button>

      {open && (
        <div role="menu"
          className={`absolute z-50 mt-2 w-64 origin-top-right animate-fade-up overflow-hidden rounded-xl border border-line bg-surface shadow-pop ${align === "right" ? "right-0" : "left-0"}`}>
          <div className="flex items-center gap-3 border-b border-line px-4 py-3">
            <Avatar user={user} size="h-10 w-10 text-sm" />
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-ink">{name}</p>
              <p className="truncate text-xs text-muted">{user.email}</p>
              <span className="mt-1 inline-block rounded-full bg-primary-soft px-2 py-0.5 text-[0.68rem] font-semibold text-primary">
                {t(user.role_display)}
              </span>
            </div>
          </div>
          <div className="p-1.5">
            <Link role="menuitem" to={homePathFor(user)} onClick={() => setOpen(false)}
              className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-ink hover:bg-canvas">
              <LayoutDashboard size={16} className="text-muted" /> {user.role === "applicant" ? t("Dashboard") : t("Officer Desk")}
            </Link>
            <Link role="menuitem" to="/profile" onClick={() => setOpen(false)}
              className="flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-ink hover:bg-canvas">
              <UserRound size={16} className="text-muted" /> {t("My Profile")}
            </Link>
          </div>
          <div className="border-t border-line p-1.5">
            <button role="menuitem" type="button" onClick={signOut}
              className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-muted hover:bg-canvas hover:text-ink">
              <LogOut size={16} /> {t("Sign Out")}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
