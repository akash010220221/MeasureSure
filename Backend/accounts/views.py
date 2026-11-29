from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .serializers import AdminUserSerializer, OfficerSerializer, RegisterSerializer, UserProfileSerializer
from .permissions import IsAdminRole, IsOfficerOrAdmin

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """
    POST /api/auth/register/
    Public endpoint. Always creates an Applicant account.
    Returns the new user profile (no tokens — user must login separately).
    """
    queryset            = User.objects.none()
    serializer_class    = RegisterSerializer
    permission_classes  = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(
            {
                "message": "Account created successfully. Please log in.",
                "user": UserProfileSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    """
    POST /api/auth/login/
    Accepts { email, password }.
    Returns { access, refresh, user }.
    Extends SimpleJWT's TokenObtainPairView to add user profile to response.
    """
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        # Emails are stored lowercase, so normalise before authenticating
        data = request.data.copy()
        if isinstance(data.get("email"), str):
            data["email"] = data["email"].strip().lower()

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)
        payload = dict(serializer.validated_data)
        payload["user"] = UserProfileSerializer(serializer.user).data
        return Response(payload, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """
    POST /api/auth/logout/
    Blacklists the refresh token so it can no longer be used.
    The short-lived access token will expire on its own (30 min).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"error": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            token = RefreshToken(refresh_token)
            if str(token.get("user_id")) != str(request.user.id):
                return Response(
                    {"error": "This token does not belong to you."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            token.blacklist()
        except TokenError:
            return Response(
                {"error": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"message": "Logged out successfully."},
            status=status.HTTP_200_OK,
        )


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

        qs = User.objects.annotate(open_assigned_count=Count(
            "assigned_requests",
            filter=Q(assigned_requests__status__in=list(VerificationRequest.OPEN_STATUSES)),
        )).order_by("-date_joined")
        role = self.request.query_params.get("role")
        if role in User.Role.values:
            qs = qs.filter(role=role)
        search = (self.request.query_params.get("search") or "").strip()
        if search:
            qs = qs.filter(
                Q(email__icontains=search) | Q(username__icontains=search)
                | Q(first_name__icontains=search) | Q(last_name__icontains=search)
                | Q(organization__icontains=search)
            )
        return qs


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
