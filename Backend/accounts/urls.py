from django.urls import path

from . import views

urlpatterns = [
    # Public auth
    path("register/",      views.RegisterView.as_view(),  name="auth-register"),
    path("login/",         views.LoginView.as_view(),     name="auth-login"),
    path("token/refresh/", views.CookieTokenRefreshView.as_view(), name="auth-token-refresh"),
    path("logout/",        views.LogoutView.as_view(),    name="auth-logout"),

    # One-time codes (finish registration / sign-in)
    path("otp/verify/",    views.OtpVerifyView.as_view(), name="auth-otp-verify"),
    path("otp/resend/",    views.OtpResendView.as_view(), name="auth-otp-resend"),

    # Email verification
    path("verify-email/",        views.VerifyEmailView.as_view(),        name="auth-verify-email"),
    path("verify-email/resend/", views.ResendVerificationView.as_view(), name="auth-verify-email-resend"),

    # Forgot / change password
    path("password-reset/",         views.PasswordResetRequestView.as_view(), name="auth-password-reset"),
    path("password-reset/confirm/", views.PasswordResetConfirmView.as_view(), name="auth-password-reset-confirm"),
    path("change-password/",        views.ChangePasswordView.as_view(),       name="auth-change-password"),

    # Authenticated user profile
    path("profile/",       views.ProfileView.as_view(),   name="auth-profile"),

    # Officers (for assignment dropdowns / filters)
    path("officers/",      views.OfficerListView.as_view(),         name="officer-list"),

    # Admin user management
    path("users/",         views.AdminUserListView.as_view(),       name="admin-user-list"),
    path("users/counts/",  views.AdminUserCountsView.as_view(),     name="admin-user-counts"),
    path("users/<int:pk>/", views.AdminUserDetailView.as_view(),    name="admin-user-detail"),
]
