from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def health(request):
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/", include("accounts.urls")),
    path("api/", include("departments.urls")),
    path("api/", include("doctors.urls")),
    path("api/", include("appointments.urls")),
    path("api/", include("consultations.urls")),
    path("api/", include("billing.urls")),
    path("api/", include("labreports.urls")),
    path("api/", include("analytics.urls")),
    path("api/", include("audit.urls")),
    path("api/", include("demo.urls")),
]
