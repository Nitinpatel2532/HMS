from django.db.models import Q
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdmin
from myhospital.pagination import AlwaysPageNumberPagination
from myhospital.schema import ChoiceItem

from .models import AuditLog
from .serializers import AuditLogSerializer

# Groups for the filter dropdown: "auth" matches every "auth.*" action.
GROUPS = {
    "auth": "Sign-in",
    "patient": "Patients",
    "appointment": "Appointments",
    "consultation": "Visit notes",
    "invoice": "Billing",
    "report": "Lab reports",
    "doctor": "Doctors",
    "department": "Departments",
    "system": "System",
}


@extend_schema(
    parameters=[
        OpenApiParameter("group", OpenApiTypes.STR, description="A group from /api/audit-log/groups/"),
        OpenApiParameter("action", OpenApiTypes.STR, description="An exact action, e.g. invoice.paid"),
        OpenApiParameter("search", OpenApiTypes.STR),
        OpenApiParameter("date_from", OpenApiTypes.DATE),
        OpenApiParameter("date_to", OpenApiTypes.DATE),
        OpenApiParameter("actor", OpenApiTypes.INT, description="User id"),
    ]
)
class AuditLogListView(generics.ListAPIView):
    """Admin only. Filters: ?group=invoice  ?action=invoice.paid  ?search=
    ?date_from=  ?date_to=  ?actor=<user id>"""

    serializer_class = AuditLogSerializer
    permission_classes = [IsAdmin]
    pagination_class = AlwaysPageNumberPagination

    def get_queryset(self):
        queryset = AuditLog.objects.select_related("actor")
        if self.request.user.is_demo:
            # The demo admin sees the demo's activity only.
            queryset = queryset.filter(actor__is_demo=True)
        params = self.request.query_params
        if params.get("group") in GROUPS:
            queryset = queryset.filter(action__startswith=params["group"] + ".")
        if params.get("action"):
            queryset = queryset.filter(action=params["action"])
        if params.get("actor"):
            queryset = queryset.filter(actor_id=params["actor"])
        if params.get("date_from"):
            queryset = queryset.filter(created_at__date__gte=params["date_from"])
        if params.get("date_to"):
            queryset = queryset.filter(created_at__date__lte=params["date_to"])
        term = params.get("search", "").strip()
        if term:
            queryset = queryset.filter(
                Q(summary__icontains=term)
                | Q(actor_email__icontains=term)
                | Q(actor__first_name__icontains=term)
                | Q(actor__last_name__icontains=term)
            )
        return queryset


class AuditGroupsView(APIView):
    permission_classes = [IsAdmin]

    @extend_schema(responses=ChoiceItem(many=True))
    def get(self, request):
        return Response([{"value": k, "label": v} for k, v in GROUPS.items()])
