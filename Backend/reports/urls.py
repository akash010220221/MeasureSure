from django.urls import path

from . import views

urlpatterns = [
    path("reports/summary/",          views.AnalyticsSummary.as_view(),   name="reports-summary"),
    path("reports/requests.csv",      views.RequestsExport.as_view(),     name="reports-requests-csv"),
    path("reports/certificates.csv",  views.CertificatesExport.as_view(), name="reports-certificates-csv"),
]
