from django.urls import path

from . import views

urlpatterns = [
    path("verification-requests/",          views.VerificationRequestList.as_view(),   name="vr-list"),
    path("verification-requests/counts/",   views.VerificationRequestCounts.as_view(), name="vr-counts"),
    path("verification-requests/<int:pk>/", views.VerificationRequestDetail.as_view(), name="vr-detail"),
    path("verification-requests/<int:pk>/transition/",
         views.VerificationRequestTransition.as_view(), name="vr-transition"),
    path("verification-requests/<int:pk>/assign/",
         views.VerificationRequestAssign.as_view(), name="vr-assign"),
    path("verification-requests/<int:pk>/withdraw/",
         views.VerificationRequestWithdraw.as_view(), name="vr-withdraw"),
    path("verification-requests/<int:pk>/verification-type/",
         views.VerificationRequestType.as_view(), name="vr-verification-type"),
    path("verification-requests/<int:pk>/payment/",
         views.PaymentSubmit.as_view(), name="vr-payment"),
    path("verification-requests/<int:pk>/payment/review/",
         views.PaymentReview.as_view(), name="vr-payment-review"),
    path("verification-requests/<int:pk>/documents/",
         views.RequestDocumentListCreate.as_view(), name="vr-documents"),
    path("documents/<int:doc_pk>/",          views.RequestDocumentDetail.as_view(),   name="document-detail"),
    path("documents/<int:doc_pk>/download/", views.RequestDocumentDownload.as_view(), name="document-download"),
    path("submit-verification/",            views.VerificationSubmit.as_view(),        name="submit-verification"),
    path("instruments/<int:pk>/request-verification/",
         views.InstrumentRequestVerification.as_view(), name="instrument-request-verification"),
]
