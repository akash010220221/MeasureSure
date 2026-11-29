import { lazy, Suspense } from "react";
import { useEffect } from "react";
import { BrowserRouter, Routes, Route, Outlet, useLocation } from "react-router-dom";

import { AuthProvider } from "./context/AuthContext";
import { I18nProvider } from "./i18n";

// Layout
import Navbar         from "./components/Navbar";
import Footer         from "./components/Footer";
import ProtectedRoute from "./components/ProtectedRoute";
import AppShell       from "./components/AppShell";

// Pages
import LandingPage      from "./pages/LandingPage";
import LoginPage        from "./pages/auth/LoginPage";
import RegisterPage     from "./pages/auth/RegisterPage";
import VerificationForm from "./pages/VerificationForm";
import TrackStatus      from "./pages/TrackStatus";
import ContactPage      from "./pages/ContactPage";
import AboutPage        from "./pages/AboutPage";
import ServicesPage     from "./pages/ServicesPage";
import NotFoundPage     from "./pages/NotFoundPage";
import ApplicantDashboard from "./pages/ApplicantDashboard";
const OfficerDesk = lazy(() => import("./pages/officer/OfficerDesk"));
const OfficerRequestDetail = lazy(() => import("./pages/officer/OfficerRequestDetail"));
const ManageUsers = lazy(() => import("./pages/admin/ManageUsers"));
// Charts library is large and staff-only: load it only when the page is opened
const AnalyticsPage = lazy(() => import("./pages/staff/AnalyticsPage"));
import VerifyCertificate  from "./pages/VerifyCertificate";
import ProfilePage        from "./pages/ProfilePage";
import ForgotPasswordPage from "./pages/auth/ForgotPasswordPage";
import ResetPasswordPage  from "./pages/auth/ResetPasswordPage";
import VerifyEmailPage    from "./pages/auth/VerifyEmailPage";

const STAFF = ["officer", "admin"];

/** Scroll to the top on navigation (but not when only the ?query changes). */
function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo({ top: 0, behavior: "instant" }); }, [pathname]);
  return null;
}

/** Public website: header + footer around the page. */
function PublicLayout() {
  const { pathname } = useLocation();
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main id="main-content" tabIndex={-1} key={pathname} className="flex-1 animate-fade-in focus:outline-none">
        <Outlet />
      </main>
      <Footer />
    </div>
  );
}

function App() {
  return (
    <I18nProvider>
    <AuthProvider>
      <BrowserRouter>
        <ScrollToTop />
        <Routes>
          <Route element={<PublicLayout />}>
            {/* Public */}
            <Route path="/"         element={<LandingPage />} />
            <Route path="/about"    element={<AboutPage />} />
            <Route path="/contact"  element={<ContactPage />} />
            <Route path="/services" element={<ServicesPage />} />
            <Route path="/login"    element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/forgot-password"                element={<ForgotPasswordPage />} />
            <Route path="/reset-password/:uid/:token"     element={<ResetPasswordPage />} />
            <Route path="/verify-email/:token"            element={<VerifyEmailPage />} />
            <Route path="/verify-certificate"       element={<VerifyCertificate />} />
            <Route path="/verify-certificate/:code" element={<VerifyCertificate />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>

          {/* Signed-in workspace: sidebar layout */}
          <Route element={<AppShell />}>
            <Route path="/profile" element={
              <ProtectedRoute><ProfilePage /></ProtectedRoute>
            } />
            <Route path="/dashboard" element={
              <ProtectedRoute roles={["applicant"]}><ApplicantDashboard /></ProtectedRoute>
            } />
            <Route path="/submit" element={
              <ProtectedRoute roles={["applicant"]}><VerificationForm /></ProtectedRoute>
            } />
            <Route path="/track" element={
              <ProtectedRoute><TrackStatus /></ProtectedRoute>
            } />

            {/* Officers & administrators */}
            <Route path="/officer" element={
              <ProtectedRoute roles={STAFF}><OfficerDesk /></ProtectedRoute>
            } />
            <Route path="/officer/requests/:id" element={
              <ProtectedRoute roles={STAFF}><OfficerRequestDetail /></ProtectedRoute>
            } />

            <Route path="/analytics" element={
              <ProtectedRoute roles={STAFF}>
                <Suspense fallback={<div className="container-app py-10"><div className="skeleton h-8 w-48" /><div className="skeleton mt-6 h-72 w-full" /></div>}>
                  <AnalyticsPage />
                </Suspense>
              </ProtectedRoute>
            } />

            {/* Administrators */}
            <Route path="/manage/users" element={
              <ProtectedRoute roles={["admin"]}><ManageUsers /></ProtectedRoute>
            } />

          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
    </I18nProvider>
  );
}

export default App;
