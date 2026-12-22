from django.db.models import Count, Q
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.models import User
from accounts.permissions import IsAdmin

from .models import Department
from .serializers import DepartmentSerializer


class DepartmentViewSet(viewsets.ModelViewSet):
    """Anyone can list active departments; only admins manage them."""

    serializer_class = DepartmentSerializer
    http_method_names = ["get", "post", "patch", "delete", "options"]

    def get_permissions(self):
        if self.action in ("list", "retrieve"):
            return [AllowAny()]
        return [IsAdmin()]

    def get_queryset(self):
        queryset = Department.objects.annotate(
            doctor_count=Count("doctors", filter=Q(doctors__is_active=True))
        ).order_by("name")
        user = self.request.user
        is_admin = user.is_authenticated and user.role == User.Role.ADMIN
        if not is_admin:
            queryset = queryset.filter(is_active=True)
        return queryset

    def destroy(self, request, *args, **kwargs):
        department = self.get_object()
        if department.doctors.exists() or department.appointments.exists():
            return Response(
                {"detail": "This department has doctors or appointments. Deactivate it instead."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        department.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
