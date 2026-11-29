"""
The refresh token lives in an httpOnly cookie, never in JavaScript-readable
storage or response bodies. The short-lived access token is returned in the
JSON body and kept only in memory by the frontend.

Cookie: httpOnly, SameSite=Strict (not sent with cross-site requests, which
also protects the cookie-authenticated refresh/logout endpoints from CSRF),
Secure outside DEBUG, and scoped to /api/auth/.
"""

from django.conf import settings
from rest_framework_simplejwt.tokens import RefreshToken


def _max_age():
    return int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())


def set_refresh_cookie(response, refresh):
    response.set_cookie(
        settings.JWT_REFRESH_COOKIE,
        str(refresh),
        max_age=_max_age(),
        httponly=True,
        secure=settings.JWT_COOKIE_SECURE,
        samesite=settings.JWT_COOKIE_SAMESITE,
        path=settings.JWT_COOKIE_PATH,
    )
    return response


def clear_refresh_cookie(response):
    response.delete_cookie(
        settings.JWT_REFRESH_COOKIE,
        path=settings.JWT_COOKIE_PATH,
        samesite=settings.JWT_COOKIE_SAMESITE,
    )
    return response


def refresh_from_request(request):
    """
    An explicit token in the JSON body (API clients/tools) wins; browsers send an
    empty body and the httpOnly cookie is used.
    """
    return request.data.get("refresh") or request.COOKIES.get(settings.JWT_REFRESH_COOKIE) or ""


def new_session(user):
    """(access_token_str, RefreshToken) for a freshly signed-in user."""
    refresh = RefreshToken.for_user(user)
    return str(refresh.access_token), refresh
