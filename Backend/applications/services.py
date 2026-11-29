from django.db import IntegrityError, transaction
from rest_framework import serializers

from .models import VerificationRequest


def open_verification_request(applicant, instrument):
    """
    Open a new VerificationRequest for `instrument` on behalf of `applicant`.
    Raises a DRF ValidationError (keyed on serial_number) if the instrument
    belongs to someone else or already has an open request.
    Call inside a transaction that has locked the instrument row.
    """
    if instrument.owner_id != applicant.id:
        raise serializers.ValidationError({
            "serial_number": ["This serial number is already registered to another "
                              "account. Please contact the Legal Metrology office."],
        })

    open_request = instrument.verification_requests.filter(
        status__in=VerificationRequest.OPEN_STATUSES
    ).first()
    if open_request:
        raise serializers.ValidationError({
            "serial_number": [f"This instrument already has an open request "
                              f"({open_request.reference}). Track it instead of "
                              f"submitting again."],
        })

    try:
        # Savepoint so a lost race doesn't break the caller's transaction
        with transaction.atomic():
            return VerificationRequest.objects.create(applicant=applicant, instrument=instrument)
    except IntegrityError:
        # A concurrent submission got past the check above
        raise serializers.ValidationError({
            "serial_number": ["This instrument was just submitted. Please refresh and "
                              "check your requests."],
        })
