import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import {
  Scale, Menu, X, LogIn, LogOut, UserPlus, Home,
  Info, Wrench, Phone, FileText, Search, UserCircle, LayoutDashboard, Users, BarChart3
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const NAV_LINKS = [
  { label: "Home",     to: "/",         icon: Home },
  { label: "About",    to: "/about",    icon: Info },
  { label: "Services", to: "/services", icon: Wrench },
  { label: "Contact",  to: "/contact",  icon: Phone },
];

export default function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const isApplicant = !user || user.role === "applicant";
  const homeLink = !user ? null
    : isApplicant
      ? { label: "Dashboard", to: "/dashboard", icon: LayoutDashboard }
      : { label: "Officer Desk", to: "/officer", icon: LayoutDashboard };
  const staffLinks = [
    ...(user && !isApplicant ? [{ label: "Analytics", to: "/analytics", icon: BarChart3 }] : []),
    ...(user?.role === "admin" ? [{ label: "Manage Users", to: "/manage/users", icon: Users }] : []),
  ];
  const navLinks = homeLink
    ? [NAV_LINKS[0], homeLink, ...staffLinks, ...NAV_LINKS.slice(1)]
    : NAV_LINKS;
  // Staff work from the Officer Desk; applicants track their own requests
  const trackLink = isApplicant
    ? { to: "/track", label: "Track Status" }
    : { to: "/officer", label: "Officer Desk" };

  const handleLogout = async () => {
    setMenuOpen(false);
    await logout();
    navigate("/");
  };

  const isActive = (path) =>
    path === "/" ? location.pathname === "/" : location.pathname.startsWith(path);

  return (
    <header className="sticky top-0 z-50 shadow-lg">

      {/* ── Top utility bar ───────────────────────────────────────────── */}
      <div className="bg-[#1a3a6b] px-4 py-1.5 text-xs text-blue-200">
        <div className="mx-auto flex max-w-7xl items-center justify-between">
          <span>Government of India &nbsp;|&nbsp; Ministry of Consumer Affairs, Food &amp; Public Distribution</span>
          <div className="flex items-center gap-4">
            <span>Screen Reader Access</span>
            <span>|</span>
            <span>Skip to Main Content</span>
            <span>|</span>
            <span className="font-semibold text-white">English</span>
          </div>
        </div>
      </div>

      {/* ── Brand bar ─────────────────────────────────────────────────── */}
      <div className="bg-white px-4 py-3 border-b-4 border-[#f4a700]">
        <div className="mx-auto flex max-w-7xl items-center justify-between">
          {/* Logo + Name */}
          <Link to="/" className="flex items-center gap-4">
            {/* Government emblem placeholder */}
            <div className="flex h-16 w-16 items-center justify-center rounded-full
                            bg-[#1a3a6b] shadow-md">
              <Scale size={32} className="text-[#f4a700]" />
            </div>
            <div>
              <p className="text-xs font-medium text-gray-500 uppercase tracking-widest">
                Government of India
              </p>
              <h1 className="text-lg font-bold leading-tight text-[#1a3a6b]">
                MeasureSure
              </h1>
              <p className="text-xs text-gray-500">
                Online Verification System for Weighing &amp; Measuring Instruments
              </p>
            </div>
          </Link>

          {/* Auth buttons — desktop */}
          <div className="hidden items-center gap-3 md:flex">
            {isApplicant && (
              <Link
                to="/submit"
                className="flex items-center gap-2 rounded border border-[#1a3a6b]
                           px-4 py-2 text-sm font-medium text-[#1a3a6b]
                           hover:bg-[#1a3a6b] hover:text-white transition-colors"
              >
                <FileText size={15} />
                Apply Now
              </Link>
            )}
            <Link
              to={trackLink.to}
              className="flex items-center gap-2 rounded border border-gray-400
                         px-4 py-2 text-sm font-medium text-gray-600
                         hover:bg-gray-100 transition-colors"
            >
              <Search size={15} />
              {trackLink.label}
            </Link>
            {user ? (
              <>
                <Link to="/profile" title="My profile"
                  className="flex items-center gap-2 rounded border-l border-gray-200 pl-3 pr-2 py-1
                             hover:bg-gray-50">
                  <UserCircle size={28} className="text-[#1a3a6b]" />
                  <div className="leading-tight">
                    <p className="text-sm font-semibold text-[#1a3a6b]">
                      {user.first_name || user.username}
                    </p>
                    <p className="text-xs text-gray-500">{user.role_display} · Profile</p>
                  </div>
                </Link>
                <button
                  onClick={handleLogout}
                  className="flex items-center gap-2 rounded border border-red-300
                             px-4 py-2 text-sm font-medium text-red-600
                             hover:bg-red-50 transition-colors"
                >
                  <LogOut size={15} />
                  Sign Out
                </button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  className="flex items-center gap-2 rounded bg-[#1a3a6b]
                             px-4 py-2 text-sm font-medium text-white
                             hover:bg-[#152f58] transition-colors"
                >
                  <LogIn size={15} />
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="flex items-center gap-2 rounded bg-[#f4a700]
                             px-4 py-2 text-sm font-bold text-[#1a3a6b]
                             hover:bg-[#e09900] transition-colors"
                >
                  <UserPlus size={15} />
                  Register
                </Link>
              </>
            )}
          </div>

          {/* Mobile menu button */}
          <button
            className="rounded p-2 text-[#1a3a6b] hover:bg-gray-100 md:hidden"
            onClick={() => setMenuOpen(!menuOpen)}
          >
            {menuOpen ? <X size={24} /> : <Menu size={24} />}
          </button>
        </div>
      </div>

      {/* ── Main navigation bar ───────────────────────────────────────── */}
      <nav className="bg-[#1a3a6b] px-4">
        <div className="mx-auto hidden max-w-7xl items-center md:flex">
          {navLinks.map(({ label, to, icon: Icon }) => (
            <Link
              key={to}
              to={to}
              className={`flex items-center gap-1.5 border-b-4 px-5 py-3 text-sm
                          font-medium transition-colors
                          ${isActive(to)
                            ? "border-[#f4a700] text-[#f4a700]"
                            : "border-transparent text-blue-100 hover:border-blue-300 hover:text-white"
                          }`}
            >
              <Icon size={15} />
              {label}
            </Link>
          ))}

          {/* Services dropdown hint */}
          <div className="ml-auto flex items-center gap-1 py-3 text-xs text-blue-300">
            <span>Helpline:</span>
            <span className="font-semibold text-white">1800-XXX-XXXX</span>
            <span className="ml-3">|</span>
            <span className="ml-3">Monday – Friday, 9 AM – 5 PM</span>
          </div>
        </div>

        {/* Mobile nav links */}
        {menuOpen && (
          <div className="border-t border-blue-700 py-2 md:hidden">
            {navLinks.map(({ label, to, icon: Icon }) => (
              <Link
                key={to}
                to={to}
                onClick={() => setMenuOpen(false)}
                className="flex items-center gap-2 px-4 py-3 text-sm text-blue-100
                           hover:bg-blue-700 hover:text-white"
              >
                <Icon size={16} /> {label}
              </Link>
            ))}
            <div className="mt-2 flex flex-col gap-2 border-t border-blue-700 px-4 pt-3 pb-2">
              {user ? (
                <>
                  <p className="text-center text-sm text-blue-100">
                    Signed in as <span className="font-semibold text-white">
                      {user.first_name || user.username}</span> ({user.role_display})
                  </p>
                  <Link to="/profile" onClick={() => setMenuOpen(false)}
                    className="flex items-center justify-center gap-2 rounded border border-white
                               py-2 text-sm text-white">
                    <UserCircle size={15} /> My Profile
                  </Link>
                  <button onClick={handleLogout}
                    className="flex items-center justify-center gap-2 rounded
                               bg-white py-2 text-sm font-medium text-red-600">
                    <LogOut size={15}/> Sign Out
                  </button>
                </>
              ) : (
                <>
                  <Link to="/login"    onClick={() => setMenuOpen(false)}
                    className="flex items-center justify-center gap-2 rounded
                               bg-white py-2 text-sm font-medium text-[#1a3a6b]">
                    <LogIn size={15}/> Sign In
                  </Link>
                  <Link to="/register" onClick={() => setMenuOpen(false)}
                    className="flex items-center justify-center gap-2 rounded
                               bg-[#f4a700] py-2 text-sm font-bold text-[#1a3a6b]">
                    <UserPlus size={15}/> Register
                  </Link>
                </>
              )}
              {isApplicant && (
                <Link to="/submit" onClick={() => setMenuOpen(false)}
                  className="flex items-center justify-center gap-2 rounded
                             border border-white py-2 text-sm text-white">
                  <FileText size={15}/> Apply Now
                </Link>
              )}
              <Link to={trackLink.to} onClick={() => setMenuOpen(false)}
                className="flex items-center justify-center gap-2 rounded
                           border border-white py-2 text-sm text-white">
                <Search size={15}/> {trackLink.label}
              </Link>
            </div>
          </div>
        )}
      </nav>
    </header>
  );
}
