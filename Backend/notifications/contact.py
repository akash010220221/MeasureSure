"""Public contact form: forwards the message to SUPPORT_EMAIL."""

import logging

from django.conf import settings
from django.core.mail import EmailMessage
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

logger = logging.getLogger("notifications")


class ContactSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
    email = serializers.EmailField()
    subject = serializers.CharField(max_length=150)
    reference = serializers.CharField(max_length=30, required=False, allow_blank=True)
    message = serializers.CharField(max_length=3000)
    # Honeypot: real users never see or fill this field
    website = serializers.CharField(required=False, allow_blank=True)


class ContactView(APIView):
    """POST /api/contact/  { name, email, subject, reference?, message }"""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "contact"

    def post(self, request):
        serializer = ContactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        thanks = {"message": "Thank you. Your message has been sent - we'll reply by email."}

        if data.get("website"):
            return Response(thanks)  # bot filled the hidden field: pretend success, send nothing
        if not settings.SUPPORT_EMAIL:
            return Response({"detail": "The contact form is not set up yet. Please try again later."},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)

        body = (
            f"From: {data['name']} <{data['email']}>\n"
            f"Request reference: {data.get('reference') or '-'}\n\n"
            f"{data['message']}\n"
        )
        try:
            EmailMessage(
                subject=f"[MeasureSure contact] {data['subject']}",
                body=body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[settings.SUPPORT_EMAIL],
                reply_to=[data["email"]],
            ).send(fail_silently=False)
        except Exception:  # noqa: BLE001
            logger.exception("Contact form email failed")
            return Response({"detail": "Your message could not be sent right now. Please try again later."},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(thanks)
