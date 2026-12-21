from rest_framework import mixins, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsPatient

from .models import Appointment, BloodGroup, Department
from .serializers import AppointmentSerializer


class AppointmentViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """Patients see and book their own appointments; staff see all of them."""

    serializer_class = AppointmentSerializer

    def get_permissions(self):
        if self.action == "create":
            return [IsPatient()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Appointment.objects.select_related("patient")
        if self.request.user.role == User.Role.PATIENT:
            return queryset.filter(patient=self.request.user)
        return queryset

    def perform_create(self, serializer):
        serializer.save(patient=self.request.user)


class AppointmentOptionsView(APIView):
    """Choices for the booking form, so the frontend never hardcodes them."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {
                "departments": [{"value": v, "label": l} for v, l in Department.choices],
                "blood_groups": [{"value": v, "label": l} for v, l in BloodGroup.choices],
            }
        )
