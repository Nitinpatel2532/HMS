from django.urls import path
from rest_framework.routers import DefaultRouter

from .internal import SendRemindersView
from .views import AppointmentViewSet

router = DefaultRouter()
router.register("appointments", AppointmentViewSet, basename="appointment")

urlpatterns = [
    path("internal/send-reminders/", SendRemindersView.as_view(), name="send-reminders"),
    *router.urls,
]
