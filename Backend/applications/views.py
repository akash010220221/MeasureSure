from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsApplicant, IsOfficerOrAdmin

from instruments.models import Instrument

from .models import VerificationRequest
from .serializers import (
    TransitionSerializer,
    VerificationRequestDetailSerializer,
    VerificationRequestSerializer,
    VerificationSubmissionSerializer,
)
from .services import open_verification_request, transition_request


def requests_visible_to(user):
    qs = VerificationRequest.objects.select_related(
        "instrument", "instrument__owner", "applicant", "assigned_officer"
    )
    if user.role in ("officer", "admin"):
        return qs
    return qs.filter(applicant=user)


class VerificationRequestList(generics.ListAPIView):
    """GET /api/verification-requests/
       Applicants: their own requests. Officers/admins: all requests.
       Optional filters: ?status=submitted  ?assigned=me|unassigned (staff)"""

    serializer_class = VerificationRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = requests_visible_to(self.request.user)
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status__in=status_filter.split(","))
        assigned = self.request.query_params.get("assigned")
        if assigned == "me":
            qs = qs.filter(assigned_officer=self.request.user)
        elif assigned == "unassigned":
            qs = qs.filter(assigned_officer__isnull=True)
        return qs


class VerificationRequestDetail(generics.RetrieveAPIView):
    """GET /api/verification-requests/<pk>/
       Other people's requests return 404, so IDs cannot be probed."""

    serializer_class = VerificationRequestDetailSerializer
    permission_classes = [IsAuthenticated]

    @staticmethod
    def get_queryset_for(user):
        return requests_visible_to(user).prefetch_related(
            "history__changed_by", "inspection__readings", "inspection__officer"
        )

    def get_queryset(self):
        return self.get_queryset_for(self.request.user)


class VerificationSubmit(generics.CreateAPIView):
    """POST /api/submit-verification/ (applicants only)
       Registers / reuses the instrument and opens a verification request."""

    serializer_class = VerificationSubmissionSerializer
    permission_classes = [IsAuthenticated, IsApplicant]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vr = serializer.save(applicant=request.user)
        return Response(VerificationRequestSerializer(vr).data, status=status.HTTP_201_CREATED)


class InstrumentRequestVerification(generics.GenericAPIView):
    """POST /api/instruments/<pk>/request-verification/ (owner applicant only)
       One-click re-verification of an instrument already in the account.
       Other people's instruments return 404."""

    permission_classes = [IsAuthenticated, IsApplicant]

    def post(self, request, pk):
        with transaction.atomic():
            instrument = get_object_or_404(
                Instrument.objects.select_for_update(), pk=pk, owner=request.user
            )
            vr = open_verification_request(request.user, instrument)
        return Response(VerificationRequestSerializer(vr).data, status=status.HTTP_201_CREATED)


class VerificationRequestTransition(generics.GenericAPIView):
    """POST /api/verification-requests/<pk>/transition/   (officer / admin)
       Body: { to_status, remarks?, scheduled_at?, location? }
       Returns the updated request with history and inspection."""

    serializer_class = TransitionSerializer
    permission_classes = [IsAuthenticated, IsOfficerOrAdmin]

    def post(self, request, pk):
        get_object_or_404(VerificationRequest, pk=pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        transition_request(pk, request.user, **serializer.validated_data)
        vr = VerificationRequestDetail.get_queryset_for(request.user).get(pk=pk)
        return Response(VerificationRequestDetailSerializer(vr, context={"request": request}).data)
