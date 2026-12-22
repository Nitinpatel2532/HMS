from django.urls import path

from . import views

urlpatterns = [
    path("audit-log/", views.AuditLogListView.as_view(), name="audit-log"),
    path("audit-log/groups/", views.AuditGroupsView.as_view(), name="audit-log-groups"),
]
