from django.urls import path

from . import views

urlpatterns = [
    path("lab-reports/", views.LabReportListView.as_view(), name="labreport-list"),
    path("lab-reports/<int:pk>/", views.LabReportDetailView.as_view(), name="labreport-detail"),
    path("lab-reports/<int:pk>/file/", views.LabReportFileView.as_view(), name="labreport-file"),
]
