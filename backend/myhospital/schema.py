"""Shared pieces for the OpenAPI schema behind /api/docs/."""

from drf_spectacular.contrib.rest_framework_simplejwt import SimpleJWTScheme
from drf_spectacular.types import OpenApiTypes
from rest_framework import serializers


class DemoAwareJWTScheme(SimpleJWTScheme):
    """Our JWT class adds demo limits but is a plain Bearer token to API clients."""

    target_class = "demo.guard.DemoAwareJWTAuthentication"
    name = "jwtAuth"


class DetailResponse(serializers.Serializer):
    detail = serializers.CharField()


class ChoiceItem(serializers.Serializer):
    value = serializers.CharField()
    label = serializers.CharField()


PDF_RESPONSE = {(200, "application/pdf"): OpenApiTypes.BINARY}
FILE_RESPONSE = {(200, "application/octet-stream"): OpenApiTypes.BINARY}
