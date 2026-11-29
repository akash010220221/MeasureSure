from django.http import HttpResponse
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsOfficerOrAdmin

from .analytics import build_summary, parse_date, parse_months
from .exports import certificates_csv, requests_csv


class AnalyticsSummary(APIView):
    """GET /api/reports/summary/?months=3|6|12|24   (officers and admins)"""

    permission_classes = [IsAuthenticated, IsOfficerOrAdmin]

    def get(self, request):
        return Response(build_summary(parse_months(request.query_params.get("months"))))


class _CsvExport(APIView):
    permission_classes = [IsAuthenticated, IsOfficerOrAdmin]
    filename = "export"

    def csv_response(self, content):
        stamp = timezone.localdate().isoformat()
        response = HttpResponse(content, content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="{self.filename}-{stamp}.csv"'
        response["Cache-Control"] = "no-store"
        return response

    def dates(self, request):
        return parse_date(request.query_params.get("from")), parse_date(request.query_params.get("to"))


class RequestsExport(_CsvExport):
    """GET /api/reports/requests.csv?from=YYYY-MM-DD&to=YYYY-MM-DD&status=approved,rejected"""

    filename = "verification-requests"

    def get(self, request):
        date_from, date_to = self.dates(request)
        return self.csv_response(requests_csv(date_from, date_to, request.query_params.get("status")))


class CertificatesExport(_CsvExport):
    """GET /api/reports/certificates.csv?from=YYYY-MM-DD&to=YYYY-MM-DD  (by issue date)"""

    filename = "certificates"

    def get(self, request):
        return self.csv_response(certificates_csv(*self.dates(request)))
