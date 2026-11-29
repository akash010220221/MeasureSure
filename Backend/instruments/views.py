from django.db.models import Prefetch
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from applications.models import VerificationRequest

from .models import Instrument
from .serializers import InstrumentWithStatusSerializer


def instruments_visible_to(user):
    qs = Instrument.objects.select_related("owner").prefetch_related(
        Prefetch(
            "verification_requests",
            queryset=VerificationRequest.objects.select_related("certificate")
            .order_by("-created_at", "-id"),
        )
    )
    if user.role in ("officer", "admin"):
        return qs
    return qs.filter(owner=user)


class InstrumentList(generics.ListAPIView):
    """GET /api/instruments/ → applicants: their own; officers/admins: all.
       Instruments are registered through /api/submit-verification/."""

    serializer_class = InstrumentWithStatusSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return instruments_visible_to(self.request.user)


class InstrumentDetail(generics.RetrieveAPIView):
    """GET /api/instruments/<pk>/ (404 if it is not visible to the user)."""

    serializer_class = InstrumentWithStatusSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return instruments_visible_to(self.request.user)
