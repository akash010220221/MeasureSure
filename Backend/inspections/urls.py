from django.urls import path

from . import views

urlpatterns = [
    path("inspections/<int:pk>/readings/",
         views.InspectionReadingCreate.as_view(), name="inspection-reading-create"),
    path("inspections/<int:pk>/readings/<int:reading_pk>/",
         views.InspectionReadingDelete.as_view(), name="inspection-reading-delete"),
    path("inspections/<int:pk>/complete/",
         views.InspectionComplete.as_view(), name="inspection-complete"),
]
