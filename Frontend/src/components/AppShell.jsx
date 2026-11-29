import { Suspense, useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import {
  LayoutDashboard, FilePlus2, ListChecks, ShieldCheck, UserRound, ClipboardList, BarChart3,
  Users, PanelLeftClose, PanelLeftOpen, Menu, X, LifeBuoy, Globe,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { msg, useT } from "../i18n";
import LanguageSwitcher from "./LanguageSwitcher";
import Logo, { LogoMark } from "./ui/Logo";
import ProfileMenu from "./ui/ProfileMenu";

const SIDEBAR_KEY = "ms_sidebar_collapsed";

function navFor(user) {
  if (!user) return [];
  if (user.role === "applicant") {
    return [
      { to: "/dashboard", label: msg("Dashboard"), icon: LayoutDashboard },
      { to: "/submit", label: msg("Apply for Verification"), icon: FilePlus2 },
      { to: "/track", label: msg("My Requests"), icon: ListChecks },
      { to: "/verify-certificate", label: msg("Verify Certificate"), icon: ShieldCheck },
      { to: "/profile", label: msg("My Profile"), icon: UserRound },
    ];
  }
  return [
    { to: "/officer", label: msg("Officer Desk"), icon: ClipboardList },
    { to: "/track", label: msg("All Requests"), icon: ListChecks },
    { to: "/analytics", label: msg("Analytics"), icon: BarChart3 },
    ...(user.role === "admin" ? [{ to: "/manage/users", label: msg("Manage Users"), icon: Users }] : []),
    { to: "/verify-certificate", label: msg("Verify Certificate"), icon: ShieldCheck },
    { to: "/profile", label: msg("My Profile"), icon: UserRound },
  ];
}

function readCollapsed() {
  try { return localStorage.getItem(SIDEBAR_KEY) === "1"; } catch { return false; }
}

function SidebarNav({ items, collapsed, onNavigate }) {
  const { t } = useT();
  return (
    <nav aria-label={t("Workspace navigation")} className="flex flex-col gap-1">
      {items.map(({ to, label, icon: Icon }) => (
        <NavLink key={to} to={to} onClick={onNavigate} title={collapsed ? t(label) : undefined}
          end={to === "/officer"}
          className={({ isActive }) => `group relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
            isActive ? "bg-primary-soft text-primary" : "text-muted hover:bg-slate-100 hover:text-ink"} ${collapsed ? "justify-center px-0" : ""}`}>
          {({ isActive }) => (
            <>
              {isActive && <span className="absolute inset-y-2 left-0 w-0.5 rounded-full bg-primary" aria-hidden="true" />}
              <Icon size={18} className="shrink-0 transition-transform duration-300 group-hover:scale-110" aria-hidden="true" />
              {!collapsed && <span className="truncate">{t(label)}</span>}
            </>
          )}
        </NavLink>
      ))}
    </nav>
  );
}

/** Layout for signed-in pages: collapsible sidebar + top bar. */
export default function AppShell() {
  const { t } = useT();
  const { user } = useAuth();
  const location = useLocation();
  const [collapsed, setCollapsed] = useState(readCollapsed);
  const [drawerFor, setDrawerFor] = useState(null);           // pathname the drawer was opened on
  const drawerOpen = drawerFor === location.pathname;          // route change closes it

  useEffect(() => {
    try { localStorage.setItem(SIDEBAR_KEY, collapsed ? "1" : "0"); } catch { /* ignore */ }
  }, [collapsed]);

  // Not signed in yet: let ProtectedRoute show its loader / redirect without the chrome
  if (!user) {
    return <main id="main-content" tabIndex={-1} className="min-h-screen bg-canvas focus:outline-none"><Outlet /></main>;
  }

  const items = navFor(user);
  const closeDrawer = () => setDrawerFor(null);

  return (
    <div className="flex min-h-screen bg-canvas">
      <a href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-3 focus:z-50 focus:rounded-lg focus:bg-ink focus:px-3 focus:py-2 focus:text-sm focus:text-white">
        {t("Skip to main content")}
      </a>

      {/* Desktop sidebar */}
      <aside className={`sticky top-0 hidden h-screen shrink-0 flex-col border-r border-line bg-surface transition-[width] duration-300 lg:flex ${
        collapsed ? "w-[76px]" : "w-64"}`}>
        <div className={`flex h-16 items-center border-b border-line ${collapsed ? "justify-center" : "px-5"}`}>
          {collapsed ? <Link to="/" aria-label="MeasureSure home"><LogoMark size={32} /></Link> : <Logo />}
        </div>
        <div className="flex-1 overflow-y-auto p-3">
          {!collapsed && (
            <p className="mb-2 px-3 text-[0.68rem] font-semibold uppercase tracking-[0.14em] text-subtle">
              {user.role === "applicant" ? t("Applicant") : t(user.role_display)}
            </p>
          )}
          <SidebarNav items={items} collapsed={collapsed} />
        </div>
        <div className="space-y-1 border-t border-line p-3">
          <Link to="/contact" title={collapsed ? t("Help and support") : undefined}
            className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm text-muted hover:bg-slate-100 hover:text-ink ${collapsed ? "justify-center px-0" : ""}`}>
            <LifeBuoy size={18} aria-hidden="true" />{!collapsed && t("Help and support")}
          </Link>
          <button type="button" onClick={() => setCollapsed((c) => !c)}
            aria-label={collapsed ? t("Expand sidebar") : t("Collapse sidebar")}
            className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-sm text-muted hover:bg-slate-100 hover:text-ink ${collapsed ? "justify-center px-0" : ""}`}>
            {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
            {!collapsed && t("Collapse sidebar")}
          </button>
        </div>
      </aside>

      {/* Mobile drawer */}
      {drawerOpen && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label={t("Workspace navigation")}>
          <button type="button" className="absolute inset-0 animate-fade-in bg-ink/40 backdrop-blur-[2px]"
            onClick={closeDrawer} aria-label={t("Close menu")} />
          <aside className="relative flex h-full w-72 max-w-[85%] animate-fade-up flex-col bg-surface shadow-pop">
            <div className="flex h-16 items-center justify-between border-b border-line px-4">
              <Logo onClick={closeDrawer} />
              <button type="button" onClick={closeDrawer} className="rounded-lg p-2 text-muted hover:bg-slate-100"
                aria-label={t("Close menu")}><X size={20} /></button>
            </div>
            <div className="flex-1 overflow-y-auto p-3">
              <SidebarNav items={items} collapsed={false} onNavigate={closeDrawer} />
            </div>
            <div className="border-t border-line p-3">
              <Link to="/" onClick={closeDrawer} className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm text-muted hover:bg-slate-100">
                <Globe size={18} aria-hidden="true" /> {t("Back to website")}
              </Link>
            </div>
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-line bg-white/85 px-4 backdrop-blur-md sm:px-6">
          <button type="button" onClick={() => setDrawerFor(location.pathname)}
            className="rounded-lg p-2 text-ink hover:bg-slate-100 lg:hidden" aria-label={t("Open menu")}>
            <Menu size={22} />
          </button>
          <div className="lg:hidden"><Logo compact /></div>
          <Link to="/" className="hidden items-center gap-1.5 text-sm text-muted hover:text-ink lg:inline-flex">
            <Globe size={15} aria-hidden="true" /> {t("Back to website")}
          </Link>
          <div className="ml-auto flex items-center gap-3">
            <LanguageSwitcher />
            <ProfileMenu />
          </div>
        </header>

        <main id="main-content" tabIndex={-1} key={location.pathname}
          className="flex-1 animate-fade-in focus:outline-none">
          <Suspense fallback={<div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6"><div className="skeleton h-8 w-56" /><div className="skeleton h-72 w-full" /></div>}><Outlet /></Suspense>
        </main>
      </div>
    </div>
  );
}
