from django.urls import path

from . import views

urlpatterns = [
    path("verification-requests/",          views.VerificationRequestList.as_view(),   name="vr-list"),
    path("verification-requests/<int:pk>/", views.VerificationRequestDetail.as_view(), name="vr-detail"),
    path("verification-requests/<int:pk>/transition/",
         views.VerificationRequestTransition.as_view(), name="vr-transition"),
    path("verification-requests/<int:pk>/assign/",
         views.VerificationRequestAssign.as_view(), name="vr-assign"),
    path("submit-verification/",            views.VerificationSubmit.as_view(),        name="submit-verification"),
    path("instruments/<int:pk>/request-verification/",
         views.InstrumentRequestVerification.as_view(), name="instrument-request-verification"),
]
