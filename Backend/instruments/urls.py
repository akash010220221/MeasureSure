from django.urls import path

from . import views

urlpatterns = [
    path("instruments/",          views.InstrumentList.as_view(),   name="instrument-list"),
    path("instruments/<int:pk>/", views.InstrumentDetail.as_view(), name="instrument-detail"),
]
