from django.shortcuts import get_object_or_404
from rest_framework import serializers, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsOfficerOrAdmin
from applications.serializers import RescheduleSerializer
from applications.services import can_act_on, complete_inspection, reschedule_inspection

from .models import Inspection, InspectionReading
from .serializers import InspectionReadingSerializer, InspectionSerializer


def _editable_inspection(user, pk):
    """Inspection the user may record readings on, or raise."""
    inspection = get_object_or_404(
        Inspection.objects.select_related("request", "request__instrument"), pk=pk
    )
    if not can_act_on(user, inspection.request):
        raise PermissionDenied("This request is assigned to another officer.")
    if inspection.status != Inspection.Status.SCHEDULED:
        raise serializers.ValidationError(
            {"detail": "Readings can only be changed while the inspection is scheduled."}
        )
    return inspection


class InspectionReadingCreate(APIView):
    """POST /api/inspections/<pk>/readings/  { reference_value, indicated_value, mpe? }"""

    permission_classes = [IsAuthenticated, IsOfficerOrAdmin]

    def post(self, request, pk):
        inspection = _editable_inspection(request.user, pk)
        serializer = InspectionReadingSerializer(
            data=request.data, context={"inspection": inspection}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save(inspection=inspection)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class InspectionReadingDelete(APIView):
    """DELETE /api/inspections/<pk>/readings/<reading_pk>/"""

    permission_classes = [IsAuthenticated, IsOfficerOrAdmin]

    def delete(self, request, pk, reading_pk):
        inspection = _editable_inspection(request.user, pk)
        get_object_or_404(InspectionReading, pk=reading_pk, inspection=inspection).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class InspectionComplete(APIView):
    """POST /api/inspections/<pk>/complete/  { notes? }
       Result is PASS only if every reading is within its MPE."""

    permission_classes = [IsAuthenticated, IsOfficerOrAdmin]

    def post(self, request, pk):
        get_object_or_404(Inspection, pk=pk)
        inspection = complete_inspection(pk, request.user, notes=request.data.get("notes", ""),
                                         seal_number=str(request.data.get("seal_number", "")))
        return Response(InspectionSerializer(inspection).data)


class InspectionReschedule(APIView):
    """POST /api/inspections/<pk>/reschedule/  { scheduled_at, location?, reason? }"""

    permission_classes = [IsAuthenticated, IsOfficerOrAdmin]

    def post(self, request, pk):
        get_object_or_404(Inspection, pk=pk)
        serializer = RescheduleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        inspection = reschedule_inspection(pk, request.user, **serializer.validated_data)
        return Response(InspectionSerializer(inspection).data)
