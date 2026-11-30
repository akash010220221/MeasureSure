from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.models import update_last_login
from django.db import transaction
from django.db.models import Count, Q
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from . import otp, security
from .models import OneTimeCode
from .cookies import clear_refresh_cookie, new_session, refresh_from_request, set_refresh_cookie
from .emails import send_password_changed_email, send_verification_email
from .permissions import IsAdminRole, IsOfficerOrAdmin
from .serializers import (
    AdminUserSerializer,
    ChangePasswordSerializer,
    EmailOnlySerializer,
    OfficerSerializer,
    PasswordResetCodeSerializer,
    PasswordResetConfirmSerializer,
    RegisterSerializer,
    UserProfileSerializer,
    VerifyEmailSerializer,
    _check_new_password,
)

User = get_user_model()


class _PublicAuthView(APIView):
    """Unauthenticated endpoint: a stale token in the header must not cause a 401."""

    authentication_classes = []
    permission_classes = [AllowAny]


class RegisterView(generics.CreateAPIView):
    """
    POST /api/auth/register/
    Public endpoint. Always creates an Applicant account and emails a
    verification link; the user can sign in after verifying.
    """
    queryset            = User.objects.none()
    serializer_class    = RegisterSerializer
    authentication_classes = []
    permission_classes  = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            user = serializer.save()
            challenge = otp.start(user, OneTimeCode.Purpose.REGISTER)
        return Response(
            {
                "message": "Account created. Enter the code we emailed you to verify your email "
                           "address.",
                "user": UserProfileSerializer(user).data,
                **challenge,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(_PublicAuthView):
    """
    POST /api/auth/login/   { email, password }

    Right password, verified email → { access, user } (+ refresh cookie). Password only.
    Right password, email not verified yet (registration code never entered) →
      { otp_required: true, purpose: "verify_email", challenge, email_hint, … } and a code
      is emailed; finish at /api/auth/otp/verify/ (verifies the email and signs in).
    With LOGIN_OTP_ENABLED on, verified users also get a code step (purpose "login").
    - 401 wrong email/password
    - 429 {"code": "locked"} too many wrong passwords for this email recently
    Also rate-limited per IP address.
    """
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        password = str(request.data.get("password", ""))
        if not email or not password:
            return Response({"detail": "Enter your email and password."},
                            status=status.HTTP_400_BAD_REQUEST)

        if security.is_login_locked(email):
            return Response(
                {"detail": f"Too many failed sign-in attempts. Try again in "
                           f"{settings.LOGIN_LOCKOUT_MINUTES} minutes, or reset your password.",
                 "code": "locked"},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        user = authenticate(request, email=email, password=password)
        if user is None:
            security.record_login_failure(email)
            return Response({"detail": "Incorrect email or password.", "code": "invalid_credentials"},
                            status=status.HTTP_401_UNAUTHORIZED)

        security.clear_login_failures(email)

        if not user.email_verified:
            # Verify the address now: the emailed code both verifies it and signs in
            return Response(otp.start(user, OneTimeCode.Purpose.REGISTER))
        if settings.LOGIN_OTP_ENABLED:
            return Response(otp.start(user, OneTimeCode.Purpose.LOGIN))
        return _signed_in_response(user)


def _signed_in_response(user):
    """{ access, user } + the httpOnly refresh cookie for a fully signed-in user."""
    update_last_login(None, user)
    access, refresh = new_session(user)
    response = Response({"access": access, "user": UserProfileSerializer(user).data})
    return set_refresh_cookie(response, refresh)


class OtpVerifyView(_PublicAuthView):
    """
    POST /api/auth/otp/verify/  { challenge, code }  →  { access, user } (+ refresh cookie)

    Finishes registration (marks the email verified) or sign-in. Errors are 400 with
    a `code`: otp_invalid (+ attempts_left), otp_locked, otp_expired, otp_session_invalid.
    """
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp_verify"

    def post(self, request):
        try:
            result = otp.verify(request.data.get("challenge"), request.data.get("code"))
        except otp.OtpError as exc:
            return Response({"detail": exc.message, "code": exc.code, **exc.extra},
                            status=status.HTTP_400_BAD_REQUEST)
        user = result.user
        if result.purpose == OneTimeCode.Purpose.REGISTER and not user.email_verified:
            user.email_verified = True
            user.save(update_fields=["email_verified"])
        return _signed_in_response(user)


class OtpResendView(_PublicAuthView):
    """
    POST /api/auth/otp/resend/  { challenge }  →  same shape as the login response
    429 otp_resend_wait (+ resend_in) / otp_resend_limit; 400 otp_session_invalid.
    """
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp_resend"

    def post(self, request):
        try:
            info = otp.resend(request.data.get("challenge"))
        except otp.OtpError as exc:
            code = (status.HTTP_429_TOO_MANY_REQUESTS
                    if exc.code in ("otp_resend_wait", "otp_resend_limit") else status.HTTP_400_BAD_REQUEST)
            return Response({"detail": exc.message, "code": exc.code, **exc.extra}, status=code)
        return Response({**info, "message": "A new code has been sent."})


class LogoutView(_PublicAuthView):
    """
    POST /api/auth/logout/
    Blacklists the refresh token (from the cookie) and clears the cookie.
    Works even when the access token has already expired. The access token
    itself expires on its own within 30 minutes.
    """

    def post(self, request):
        raw = refresh_from_request(request)
        if raw:
            try:
                RefreshToken(raw).blacklist()
            except TokenError:
                pass  # already invalid: nothing to revoke
        return clear_refresh_cookie(Response({"message": "Logged out successfully."}))


class CookieTokenRefreshView(_PublicAuthView):
    """
    POST /api/auth/token/refresh/  → { access }
    Reads the refresh token from the httpOnly cookie, rotates it (the old one
    is blacklisted) and sets the new one as the cookie.
    """

    def post(self, request):
        from_cookie = not request.data.get("refresh")
        serializer = TokenRefreshSerializer(data={"refresh": refresh_from_request(request)})
        try:
            serializer.is_valid(raise_exception=True)
        except (TokenError, InvalidToken, ValidationError):
            response = Response({"detail": "Your session has expired. Please sign in again.",
                                 "code": "token_not_valid"}, status=status.HTTP_401_UNAUTHORIZED)
            # Only drop the cookie if it was the cookie's token that failed
            return clear_refresh_cookie(response) if from_cookie else response
        data = serializer.validated_data
        response = Response({"access": data["access"]})
        if "refresh" in data:  # ROTATE_REFRESH_TOKENS
            set_refresh_cookie(response, data["refresh"])
        return response


class ProfileView(generics.RetrieveUpdateAPIView):
    """
    GET  /api/auth/profile/   → return current user profile
    PUT  /api/auth/profile/   → update editable fields
    PATCH /api/auth/profile/  → partial update
    """
    serializer_class   = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class AdminUserListView(generics.ListAPIView):
    """
    GET /api/auth/users/?role=officer&search=ravi
    Admin-only: list users with their roles (newest first).
    """
    serializer_class   = AdminUserSerializer
    permission_classes = [IsAuthenticated, IsAdminRole]

    def get_queryset(self):
        from applications.models import VerificationRequest

        qs = _search_users(self.request, User.objects.all()).annotate(open_assigned_count=Count(
            "assigned_requests",
            filter=Q(assigned_requests__status__in=list(VerificationRequest.OPEN_STATUSES)),
        )).order_by("-date_joined")
        role = self.request.query_params.get("role")
        if role in User.Role.values:
            qs = qs.filter(role=role)
        return qs


def _search_users(request, qs):
    search = (request.query_params.get("search") or "").strip()
    if search:
        qs = qs.filter(
            Q(email__icontains=search) | Q(username__icontains=search)
            | Q(first_name__icontains=search) | Q(last_name__icontains=search)
            | Q(organization__icontains=search)
        )
    return qs


class AdminUserCountsView(APIView):
    """GET /api/auth/users/counts/?search=  → {"all": n, "applicant": n, "officer": n, "admin": n}"""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def get(self, request):
        qs = _search_users(request, User.objects.all())
        by_role = dict(qs.order_by().values_list("role").annotate(n=Count("id")))
        return Response({"all": sum(by_role.values()),
                         **{r: by_role.get(r, 0) for r in User.Role.values}})


class AdminUserDetailView(generics.RetrieveUpdateAPIView):
    """
    GET   /api/auth/users/<pk>/   → view any user (admin only)
    PATCH /api/auth/users/<pk>/   → update role and/or is_active only
    """
    http_method_names  = ["get", "patch", "head", "options"]
    queryset           = User.objects.all()
    serializer_class   = AdminUserSerializer
    permission_classes = [IsAuthenticated, IsAdminRole]


class OfficerListView(generics.ListAPIView):
    """
    GET /api/auth/officers/
    Officers and admins: active Verification Officers with their number of
    open assigned requests (used for assignment dropdowns and filters).
    """
    serializer_class   = OfficerSerializer
    permission_classes = [IsAuthenticated, IsOfficerOrAdmin]
    pagination_class   = None

    def get_queryset(self):
        from applications.models import VerificationRequest

        open_statuses = list(VerificationRequest.OPEN_STATUSES)
        return (
            User.objects.filter(role=User.Role.OFFICER, is_active=True)
            .annotate(open_requests=Count(
                "assigned_requests",
                filter=Q(assigned_requests__status__in=open_statuses),
            ))
            .order_by("first_name", "last_name", "email")
        )


# -- Email verification -------------------------------------------------------

class VerifyEmailView(_PublicAuthView):
    """POST /api/auth/verify-email/  { token }  (token from the emailed link)"""

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = security.user_from_email_verification_token(serializer.validated_data["token"])
        if user is None:
            return Response(
                {"detail": "This verification link is invalid or has expired. "
                           "Request a new one from the sign-in page.",
                 "code": "invalid_token"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not user.email_verified:
            user.email_verified = True
            user.save(update_fields=["email_verified"])
        return Response({"message": "Your email is verified. You can now sign in.",
                         "email": user.email})


class ResendVerificationView(_PublicAuthView):
    """
    POST /api/auth/verify-email/resend/  { email }
    Always answers the same way, so it can't be used to find registered emails.
    """
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_email"

    def post(self, request):
        serializer = EmailOnlySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email=serializer.validated_data["email"], is_active=True).first()
        if user and not user.email_verified:
            send_verification_email(user)
        return Response({"message": "If an unverified account exists for this email, "
                                    "a new verification link has been sent."})


# -- Password reset (forgot password) -----------------------------------------

class PasswordResetRequestView(_PublicAuthView):
    """
    POST /api/auth/password-reset/  { email }  →  { message, email_hint, expires_in, resend_in, code_length }
    Emails a one-time code (if the account exists). Always answers the same way, so it
    can't be used to find registered emails. Posting again = "resend code".
    """
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_email"

    def post(self, request):
        serializer = EmailOnlySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        otp.start_reset(email)
        return Response({
            "message": "If an account exists for this email, we have sent it a code to reset "
                       "the password.",
            **otp.reset_public_info(email),
        })


class PasswordResetConfirmView(_PublicAuthView):
    """
    POST /api/auth/password-reset/confirm/
      { email, code, password, password2 }   - the emailed code (current flow)
      { uid, token, password, password2 }    - a reset link emailed before codes were used
    Wrong / expired codes all get the same 400 {"code": "otp_invalid"}.
    """
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "otp_verify"

    def post(self, request):
        if "code" in request.data:
            return self._with_code(request)
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = security.user_from_password_reset(data["uid"], data["token"])
        if user is None:
            return Response(
                {"detail": "This password reset link is invalid, has already been used, or "
                           "has expired. Please request a new one.",
                 "code": "invalid_token"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        _check_new_password(data["password"], data["password2"], user)
        return _finish_password_reset(user, data["password"])

    def _with_code(self, request):
        serializer = PasswordResetCodeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        # Check the new password first so a weak password doesn't use up the code
        candidate = User.objects.filter(email=data["email"], is_active=True).first() or User(email=data["email"])
        _check_new_password(data["password"], data["password2"], candidate)
        try:
            user = otp.verify_reset(data["email"], data["code"])
        except otp.OtpError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=status.HTTP_400_BAD_REQUEST)
        return _finish_password_reset(user, data["password"])


def _finish_password_reset(user, password):
    with transaction.atomic():
        user.set_password(password)
        # Receiving the code / link proves they own the address
        user.email_verified = True
        user.save(update_fields=["password", "email_verified"])
        security.revoke_all_refresh_tokens(user)
        send_password_changed_email(user)
    security.clear_login_failures(user.email)
    return Response({"message": "Your password has been reset. You can now sign in."})


# -- Change password (signed in) ----------------------------------------------

class ChangePasswordView(APIView):
    """
    POST /api/auth/change-password/  { current_password, new_password, new_password2 }
    Signs out every other device and returns fresh tokens for this one.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        with transaction.atomic():
            user.set_password(serializer.validated_data["new_password"])
            user.save(update_fields=["password"])
            security.revoke_all_refresh_tokens(user)
            send_password_changed_email(user)
            access, refresh = new_session(user)
        response = Response({"message": "Password changed. Other devices have been signed out.",
                             "access": access})
        return set_refresh_cookie(response, refresh)
