from django.urls import path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("appointments", views.AppointmentViewSet, basename="appointment")

urlpatterns = [
    path("appointments/options/", views.AppointmentOptionsView.as_view(), name="appointment-options"),
    *router.urls,
]
