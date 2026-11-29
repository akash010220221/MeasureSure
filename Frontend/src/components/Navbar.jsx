import { useEffect, useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { Menu, X, ArrowRight } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { msg, useT } from "../i18n";
import { homePathFor } from "../constants/roles";
import LanguageSwitcher from "./LanguageSwitcher";
import Logo from "./ui/Logo";
import ProfileMenu from "./ui/ProfileMenu";

const LINKS = [
  { label: msg("Home"), to: "/", end: true },
  { label: msg("Services"), to: "/services" },
  { label: msg("Verify Certificate"), to: "/verify-certificate" },
  { label: msg("About"), to: "/about" },
  { label: msg("Contact"), to: "/contact" },
];

/** Public site header: one compact sticky bar (blurs once the page scrolls). */
export default function Navbar() {
  const { t } = useT();
  const { user } = useAuth();
  const location = useLocation();
  const [scrolled, setScrolled] = useState(false);
  const [openFor, setOpenFor] = useState(null);   // pathname the mobile menu was opened on
  const menuOpen = openFor === location.pathname; // navigating closes it automatically

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const workspace = user && {
    to: homePathFor(user),
    label: user.role === "applicant" ? t("Dashboard") : t("Officer Desk"),
  };

  const linkClass = ({ isActive }) =>
    `relative px-3 py-2 text-sm font-medium transition-colors after:absolute after:inset-x-3 after:-bottom-[1px] after:h-0.5 after:origin-left after:rounded-full after:bg-primary after:transition-transform after:duration-300 ${
      isActive ? "text-ink after:scale-x-100" : "text-muted hover:text-ink after:scale-x-0"}`;

  return (
    <header className={`sticky top-0 z-40 transition-all duration-300 ${
      scrolled || menuOpen ? "border-b border-line bg-white/85 shadow-xs backdrop-blur-md" : "border-b border-transparent bg-canvas/60"}`}>
      <a href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-ink focus:px-3 focus:py-2 focus:text-sm focus:text-white">
        {t("Skip to main content")}
      </a>

      <div className="container-app flex h-16 items-center gap-6">
        <Logo />

        <nav aria-label={t("Main navigation")} className="hidden items-center lg:flex">
          {LINKS.map((l) => (
            <NavLink key={l.to} to={l.to} end={l.end} className={linkClass}>{t(l.label)}</NavLink>
          ))}
        </nav>

        <div className="ml-auto hidden items-center gap-3 lg:flex">
          <LanguageSwitcher />
          {user ? (
            <>
              <Link to={workspace.to} className="btn btn-secondary btn-sm">
                {workspace.label} <ArrowRight size={14} />
              </Link>
              <ProfileMenu />
            </>
          ) : (
            <>
              <Link to="/login" className="btn btn-ghost btn-sm">{t("Sign In")}</Link>
              <Link to="/register" className="btn btn-primary btn-sm">{t("Register")}</Link>
            </>
          )}
        </div>

        <div className="ml-auto flex items-center gap-2 lg:hidden">
          <LanguageSwitcher />
          <button type="button" onClick={() => setOpenFor(menuOpen ? null : location.pathname)}
            aria-expanded={menuOpen} aria-controls="mobile-menu"
            aria-label={menuOpen ? t("Close menu") : t("Open menu")}
            className="rounded-lg p-2 text-ink hover:bg-slate-100">
            {menuOpen ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
      </div>

      {menuOpen && (
        <div id="mobile-menu" className="animate-fade-in border-t border-line bg-surface lg:hidden">
          <nav aria-label={t("Main navigation")} className="container-app flex flex-col py-3">
            {LINKS.map((l) => (
              <NavLink key={l.to} to={l.to} end={l.end}
                className={({ isActive }) => `rounded-lg px-3 py-2.5 text-[0.95rem] font-medium ${
                  isActive ? "bg-primary-soft text-primary" : "text-ink hover:bg-canvas"}`}>
                {t(l.label)}
              </NavLink>
            ))}
          </nav>
          <div className="container-app flex flex-col gap-2 border-t border-line py-4">
            {user ? (
              <>
                <Link to={workspace.to} className="btn btn-primary">{workspace.label}</Link>
                <Link to="/profile" className="btn btn-secondary">{t("My Profile")}</Link>
              </>
            ) : (
              <>
                <Link to="/register" className="btn btn-primary">{t("Register")}</Link>
                <Link to="/login" className="btn btn-secondary">{t("Sign In")}</Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
