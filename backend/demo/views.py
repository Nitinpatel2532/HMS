from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.serializers import TokenResponse, UserSerializer
from accounts.views import tokens_for
from audit.log import Action, record
from myhospital.schema import ChoiceItem, DetailResponse

from .accounts import ROLE_ACCOUNTS, ROLE_LABELS
from .models import DemoState
from .seed import ensure_fresh


class DemoInfoView(APIView):
    """Whether the live demo is on, and its roles. Public."""

    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(
        responses=inline_serializer(
            "DemoInfo",
            {
                "enabled": serializers.BooleanField(),
                "roles": ChoiceItem(many=True),
                "built_at": serializers.DateTimeField(allow_null=True, required=False),
            },
        )
    )
    def get(self, request):
        if not settings.DEMO_MODE:
            return Response({"enabled": False, "roles": []})
        state = DemoState.objects.filter(pk=1).first()
        return Response(
            {
                "enabled": True,
                "roles": [{"value": key, "label": label} for key, label in ROLE_LABELS.items()],
                "built_at": state.seeded_at if state else None,
            }
        )


class DemoLoginSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=list(ROLE_LABELS))


class DemoLoginView(APIView):
    """Sign in as a demo account, without a password or OTP. Builds (or rebuilds,
    once a day) the demo data first."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_scope = "demo"

    @extend_schema(request=DemoLoginSerializer, responses={200: TokenResponse, 404: DetailResponse})
    def post(self, request):
        if not settings.DEMO_MODE:
            return Response({"detail": "The demo is turned off."}, status=status.HTTP_404_NOT_FOUND)
        serializer = DemoLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        role = serializer.validated_data["role"]

        ensure_fresh()
        user = User.objects.get(email=ROLE_ACCOUNTS[role]["email"], is_demo=True)
        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])
        record(request, Action.LOGIN, f"Demo sign-in: {ROLE_LABELS[role]}", actor=user)
        return Response({**tokens_for(user), "user": UserSerializer(user).data})
