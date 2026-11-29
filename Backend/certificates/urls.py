from django.urls import path

from . import views

urlpatterns = [
    # Public verification (no login)
    path("certificates/verify/",             views.VerifyByNumber.as_view(), name="certificate-verify"),
    path("certificates/verify/<uuid:code>/", views.VerifyByCode.as_view(),   name="certificate-verify-code"),

    # Authenticated
    path("certificates/",                  views.CertificateList.as_view(),   name="certificate-list"),
    path("certificates/<int:pk>/",         views.CertificateDetail.as_view(), name="certificate-detail"),
    path("certificates/<int:pk>/pdf/",     views.CertificatePdf.as_view(),    name="certificate-pdf"),
    path("certificates/<int:pk>/revoke/",  views.CertificateRevoke.as_view(), name="certificate-revoke"),
]
