import { lazy, Suspense } from "react";
import { BrowserRouter, Routes, Route, Outlet } from "react-router-dom";

import { AuthProvider } from "./context/AuthContext";
import { I18nProvider } from "./i18n";

// Layout
import Navbar         from "./components/Navbar";
import Footer         from "./components/Footer";
import ProtectedRoute from "./components/ProtectedRoute";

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
import OfficerDesk        from "./pages/officer/OfficerDesk";
import OfficerRequestDetail from "./pages/officer/OfficerRequestDetail";
import ManageUsers        from "./pages/admin/ManageUsers";
// Charts library is large and staff-only: load it only when the page is opened
const AnalyticsPage = lazy(() => import("./pages/staff/AnalyticsPage"));
import VerifyCertificate  from "./pages/VerifyCertificate";
import ProfilePage        from "./pages/ProfilePage";
import ForgotPasswordPage from "./pages/auth/ForgotPasswordPage";
import ResetPasswordPage  from "./pages/auth/ResetPasswordPage";
import VerifyEmailPage    from "./pages/auth/VerifyEmailPage";

const STAFF = ["officer", "admin"];

function Layout() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main id="main-content" tabIndex={-1} className="flex-1 focus:outline-none"><Outlet /></main>
      <Footer />
    </div>
  );
}

function App() {
  return (
    <I18nProvider>
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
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

            {/* Logged-in only */}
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
                <Suspense fallback={<p className="p-10 text-center text-gray-500">Loading analytics…</p>}>
                  <AnalyticsPage />
                </Suspense>
              </ProtectedRoute>
            } />

            {/* Administrators */}
            <Route path="/manage/users" element={
              <ProtectedRoute roles={["admin"]}><ManageUsers /></ProtectedRoute>
            } />

            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
    </I18nProvider>
  );
}

export default App;
