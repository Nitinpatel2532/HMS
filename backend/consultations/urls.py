from django.urls import path

from . import views

urlpatterns = [
    path(
        "appointments/<int:pk>/consultation/",
        views.ConsultationView.as_view(),
        name="appointment-consultation",
    ),
    path(
        "appointments/<int:pk>/history/",
        views.PatientHistoryView.as_view(),
        name="appointment-history",
    ),
    path(
        "appointments/<int:pk>/prescription/",
        views.PrescriptionPDFView.as_view(),
        name="appointment-prescription",
    ),
]
