from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole

from .models import Certificate
from .pdf import render_certificate_pdf
from .serializers import CertificateSerializer, PublicCertificateSerializer, RevokeSerializer
from .services import revoke_certificate


def certificates_visible_to(user):
    qs = Certificate.objects.select_related(
        "request", "request__instrument", "issued_by", "revoked_by"
    )
    if user.role in ("officer", "admin"):
        return qs
    return qs.filter(request__applicant=user)


class CertificateList(generics.ListAPIView):
    """GET /api/certificates/ → applicants: their own; officers/admins: all."""

    serializer_class = CertificateSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return certificates_visible_to(self.request.user)


class CertificateDetail(generics.RetrieveAPIView):
    """GET /api/certificates/<pk>/ (404 if not yours)."""

    serializer_class = CertificateSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return certificates_visible_to(self.request.user)


class CertificatePdf(APIView):
    """GET /api/certificates/<pk>/pdf/ → application/pdf download (owner or staff)."""

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        cert = get_object_or_404(certificates_visible_to(request.user), pk=pk)
        response = HttpResponse(render_certificate_pdf(cert), content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{cert.certificate_number}.pdf"'
        response["Cache-Control"] = "no-store"
        return response


class CertificateRevoke(APIView):
    """POST /api/certificates/<pk>/revoke/  { reason }   (admin role)"""

    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request, pk):
        get_object_or_404(Certificate, pk=pk)
        serializer = RevokeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cert = revoke_certificate(pk, request.user, serializer.validated_data["reason"])
        return Response(CertificateSerializer(cert).data)


class _PublicVerifyBase(APIView):
    """Public, unauthenticated and rate-limited."""

    authentication_classes = []  # a stale token must not turn this into a 401
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "certificate_verify"

    not_found_message = "No certificate matches these details."

    def respond(self, cert):
        if cert is None:
            raise NotFound(self.not_found_message)
        return Response(PublicCertificateSerializer(cert).data)


class VerifyByCode(_PublicVerifyBase):
    """GET /api/certificates/verify/<uuid>/  — the link inside the QR code."""

    def get(self, request, code):
        return self.respond(
            Certificate.objects.select_related("request").filter(verification_code=code).first()
        )


class VerifyByNumber(_PublicVerifyBase):
    """
    GET /api/certificates/verify/?number=MS-2026-000012&serial=SN-123
    Both are required, so certificate numbers alone can't be enumerated.
    """

    not_found_message = "No certificate matches this number and serial number."

    def get(self, request):
        number = (request.query_params.get("number") or "").strip()
        serial = (request.query_params.get("serial") or "").strip()
        if not number or not serial:
            return Response(
                {"detail": "Enter both the certificate number and the instrument serial number."},
                status=400,
            )
        cert = (
            Certificate.objects.select_related("request")
            .filter(certificate_number__iexact=number)
            .first()
        )
        # Serial is checked against the frozen snapshot printed on the certificate
        printed_serial = (cert.snapshot.get("instrument", {}).get("serial_number", "") if cert else "")
        if cert and printed_serial.lower() != serial.lower():
            cert = None
        return self.respond(cert)
