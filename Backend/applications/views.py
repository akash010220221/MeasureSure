from django.db import transaction
from django.http import FileResponse
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminRole, IsApplicant, IsOfficerOrAdmin

from instruments.models import Instrument

from .models import RequestDocument, VerificationRequest
from .serializers import (
    AssignSerializer,
    DocumentUploadSerializer,
    PaymentReviewSerializer,
    PaymentSubmitSerializer,
    RequestDocumentSerializer,
    VerificationTypeSerializer,
    WithdrawSerializer,
    TransitionSerializer,
    VerificationRequestDetailSerializer,
    VerificationRequestSerializer,
    VerificationSubmissionSerializer,
)
from .services import (
    add_document,
    assign_officer,
    can_delete_document,
    can_view_documents,
    open_verification_request,
    review_payment,
    set_verification_type,
    submit_payment,
    transition_request,
    withdraw_request,
)


def requests_visible_to(user):
    qs = VerificationRequest.objects.select_related(
        "instrument", "instrument__owner", "applicant", "assigned_officer"
    )
    if user.role in ("officer", "admin"):
        return qs
    return qs.filter(applicant=user)


def filter_requests(request, qs):
    """Shared filters for the request list and its counts: ?assigned= and ?search=."""
    assigned = request.query_params.get("assigned")
    if assigned == "me":
        qs = qs.filter(assigned_officer=request.user)
    elif assigned == "unassigned":
        qs = qs.filter(assigned_officer__isnull=True)
    elif assigned and assigned.isdigit():
        qs = qs.filter(assigned_officer_id=int(assigned))

    search = (request.query_params.get("search") or "").strip()
    if search:
        ref = search.upper().removeprefix("VR-")
        q = (Q(instrument__serial_number__icontains=search) | Q(instrument__name__icontains=search)
             | Q(applicant__email__icontains=search) | Q(applicant__first_name__icontains=search)
             | Q(applicant__last_name__icontains=search)
             | Q(applicant__organization__icontains=search))
        if ref.isdigit():
            q |= Q(pk=int(ref))
        qs = qs.filter(q)
    return qs


class VerificationRequestList(generics.ListAPIView):
    """GET /api/verification-requests/
       Applicants: their own requests. Officers/admins: all requests.
       Filters: ?status=a,b  ?assigned=me|unassigned|<officer id>  ?search=text
       Paging:  ?page=N&page_size=M (otherwise the full list)"""

    serializer_class = VerificationRequestSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = requests_visible_to(self.request.user)
        status_filter = self.request.query_params.get("status")
        if status_filter:
            qs = qs.filter(status__in=status_filter.split(","))
        qs = filter_requests(self.request, qs)
        # Open queues are first come, first served; ?ordering=oldest flips the default
        if self.request.query_params.get("ordering") == "oldest":
            qs = qs.order_by("created_at", "id")
        return qs


class VerificationRequestCounts(APIView):
    """GET /api/verification-requests/counts/?assigned=&search=
       → {"by_status": {status: n}, "payments_to_confirm": n, "total": n}"""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = filter_requests(request, requests_visible_to(request.user))
        by_status = dict(qs.order_by().values_list("status").annotate(n=Count("id")))
        return Response({
            "by_status": {s: by_status.get(s, 0) for s in VerificationRequest.Status.values},
            "payments_to_confirm": qs.filter(
                status__in=VerificationRequest.OPEN_STATUSES,
                fee_status=VerificationRequest.FeeStatus.SUBMITTED).count(),
            "total": sum(by_status.values()),
        })


class VerificationRequestDetail(generics.RetrieveAPIView):
    """GET /api/verification-requests/<pk>/
       Other people's requests return 404, so IDs cannot be probed."""

    serializer_class = VerificationRequestDetailSerializer
    permission_classes = [IsAuthenticated]

    @staticmethod
    def get_queryset_for(user):
        return requests_visible_to(user).prefetch_related(
            "history__changed_by", "inspection__readings", "inspection__officer",
            "assignments__from_officer", "assignments__to_officer", "assignments__changed_by",
            "documents__uploaded_by",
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


class VerificationRequestAssign(generics.GenericAPIView):
    """POST /api/verification-requests/<pk>/assign/   (admin role only)
       Body: { "officer": <user id> }  or  { "officer": null } to unassign."""

    serializer_class = AssignSerializer
    permission_classes = [IsAuthenticated, IsAdminRole]

    def post(self, request, pk):
        get_object_or_404(VerificationRequest, pk=pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assign_officer(pk, serializer.validated_data["officer"], request.user)
        vr = VerificationRequestDetail.get_queryset_for(request.user).get(pk=pk)
        return Response(VerificationRequestDetailSerializer(vr, context={"request": request}).data)



# -- Phase 2 actions ------------------------------------------------------------

def _detail_response(request, pk):
    vr = VerificationRequestDetail.get_queryset_for(request.user).get(pk=pk)
    return Response(VerificationRequestDetailSerializer(vr, context={"request": request}).data)


def _visible_or_404(request, pk):
    return get_object_or_404(requests_visible_to(request.user), pk=pk)


class VerificationRequestWithdraw(generics.GenericAPIView):
    """POST /api/verification-requests/<pk>/withdraw/  { reason? }   (the applicant)"""

    serializer_class = WithdrawSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        _visible_or_404(request, pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        withdraw_request(pk, request.user, serializer.validated_data.get("reason", ""))
        return _detail_response(request, pk)


class VerificationRequestType(generics.GenericAPIView):
    """POST /api/verification-requests/<pk>/verification-type/  { verification_type }  (officer)"""

    serializer_class = VerificationTypeSerializer
    permission_classes = [IsAuthenticated, IsOfficerOrAdmin]

    def post(self, request, pk):
        _visible_or_404(request, pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        set_verification_type(pk, request.user, serializer.validated_data["verification_type"])
        return _detail_response(request, pk)


class PaymentSubmit(generics.GenericAPIView):
    """POST /api/verification-requests/<pk>/payment/  { reference, payment_date }  (the applicant)"""

    serializer_class = PaymentSubmitSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        _visible_or_404(request, pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        submit_payment(pk, request.user, serializer.validated_data["reference"],
                       serializer.validated_data["payment_date"])
        return _detail_response(request, pk)


class PaymentReview(generics.GenericAPIView):
    """POST /api/verification-requests/<pk>/payment/review/  { action: confirm|reject|waive, note? }"""

    serializer_class = PaymentReviewSerializer
    permission_classes = [IsAuthenticated, IsOfficerOrAdmin]

    def post(self, request, pk):
        _visible_or_404(request, pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review_payment(pk, request.user, serializer.validated_data["action"],
                       serializer.validated_data.get("note", ""))
        return _detail_response(request, pk)


class RequestDocumentListCreate(generics.GenericAPIView):
    """
    GET  /api/verification-requests/<pk>/documents/
    POST /api/verification-requests/<pk>/documents/  multipart: doc_type, file
    """

    serializer_class = DocumentUploadSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        vr = _visible_or_404(request, pk)
        return Response(RequestDocumentSerializer(vr.documents.select_related("uploaded_by"),
                                                  many=True, context={"request": request}).data)

    def post(self, request, pk):
        _visible_or_404(request, pk)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        doc = add_document(pk, request.user, serializer.validated_data["doc_type"],
                           serializer.validated_data["file"])
        return Response(RequestDocumentSerializer(doc, context={"request": request}).data,
                        status=status.HTTP_201_CREATED)


def _document_or_404(request, doc_pk):
    doc = get_object_or_404(RequestDocument.objects.select_related("request"), pk=doc_pk)
    if not can_view_documents(request.user, doc.request):
        raise NotFound()
    return doc


class RequestDocumentDetail(APIView):
    """DELETE /api/documents/<pk>/  (uploader, while the request is open)"""

    permission_classes = [IsAuthenticated]

    def delete(self, request, doc_pk):
        doc = _document_or_404(request, doc_pk)
        if not can_delete_document(request.user, doc):
            raise PermissionDenied("You can't delete this document.")
        doc.file.delete(save=False)
        doc.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class RequestDocumentDownload(APIView):
    """GET /api/documents/<pk>/download/  → the file (applicant of the request or staff)"""

    permission_classes = [IsAuthenticated]

    def get(self, request, doc_pk):
        doc = _document_or_404(request, doc_pk)
        try:
            handle = doc.file.open("rb")
        except FileNotFoundError:
            raise NotFound("The file is missing on the server.")
        response = FileResponse(handle, content_type=doc.content_type, as_attachment=True,
                                filename=doc.original_name)
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "no-store"
        return response
