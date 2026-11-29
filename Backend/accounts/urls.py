from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from . import views

urlpatterns = [
    # Public auth
    path("register/",      views.RegisterView.as_view(),  name="auth-register"),
    path("login/",         views.LoginView.as_view(),     name="auth-login"),
    path("token/refresh/", TokenRefreshView.as_view(),    name="auth-token-refresh"),
    path("logout/",        views.LogoutView.as_view(),    name="auth-logout"),

    # Authenticated user profile
    path("profile/",       views.ProfileView.as_view(),   name="auth-profile"),

    # Officers (for assignment dropdowns / filters)
    path("officers/",      views.OfficerListView.as_view(),         name="officer-list"),

    # Admin user management
    path("users/",         views.AdminUserListView.as_view(),       name="admin-user-list"),
    path("users/<int:pk>/", views.AdminUserDetailView.as_view(),    name="admin-user-detail"),
]
