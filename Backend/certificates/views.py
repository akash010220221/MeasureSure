from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsApplicant, IsOfficerOrAdmin

from .models import Instrument, VerificationRequest
from .serializers import (
    InstrumentSerializer,
    VerificationRequestSerializer,
    VerificationSubmissionSerializer,
)


def _is_staff_role(user):
    return user.role in ("officer", "admin")


class InstrumentListCreate(generics.ListCreateAPIView):
    """GET  /api/instruments/  → list all instruments   (officer / admin)
       POST /api/instruments/  → create one instrument  (officer / admin)
       Applicants register instruments through /api/submit-verification/."""

    queryset = Instrument.objects.all().order_by("-created_at")
    serializer_class = InstrumentSerializer
    permission_classes = [IsAuthenticated, IsOfficerOrAdmin]


class VerificationRequestList(generics.ListAPIView):
    """GET /api/verification-requests/
       - Officer / Admin → every request
       - Applicant       → only their own requests
       Creation goes through /api/submit-verification/."""

    serializer_class = VerificationRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = VerificationRequest.objects.select_related("instrument").order_by(
            "-created_at"
        )
        user = self.request.user
        if _is_staff_role(user):
            return qs
        # TODO: switch to an `applicant` FK once VerificationRequest is linked to User
        return qs.filter(applicant_email__iexact=user.email)


class VerificationRequestDetail(generics.RetrieveAPIView):
    """GET /api/verification-requests/<pk>/  → single request + status
       Applicants can only open their own requests; officers can open any."""

    serializer_class = VerificationRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = VerificationRequest.objects.select_related("instrument")
        user = self.request.user
        if _is_staff_role(user):
            return qs
        # Filtering (instead of a 403) means other people's IDs return 404,
        # so applicants cannot probe which request IDs exist.
        return qs.filter(applicant_email__iexact=user.email)


class VerificationSubmit(generics.CreateAPIView):
    """
    POST /api/submit-verification/   (logged-in applicants only)
    Accepts instrument info, creates (or reuses by serial_number) the
    Instrument and a VerificationRequest for the current user.
    Applicant name/email are taken from the logged-in account, not the body.
    """

    serializer_class = VerificationSubmissionSerializer
    permission_classes = [IsAuthenticated, IsApplicant]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        vr = serializer.save(
            applicant_name=user.get_full_name() or user.username,
            applicant_email=user.email,
        )
        output = VerificationRequestSerializer(vr).data
        return Response(output, status=status.HTTP_201_CREATED)
