import logging

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import ProtectedError, Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from audit.log import Action, record
from demo.scope import demo_scoped
from myhospital.emails import EmailDeliveryError
from myhospital.schema import DetailResponse

from .models import EmailOTP, User
from .otp import OTPError, issue_otp, verify_otp
from .permissions import IsAdmin, IsAdminOrReceptionist
from .serializers import (
    ForgotPasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    OTPChallengeResponse,
    PatientCreateSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
    TokenResponse,
    UserSerializer,
    VerifyOTPSerializer,
)

logger = logging.getLogger(__name__)


def tokens_for(user):
    refresh = RefreshToken.for_user(user)
    refresh["role"] = user.role
    return {"refresh": str(refresh), "access": str(refresh.access_token)}


def otp_challenge_response(email, http_status=status.HTTP_200_OK):
    return Response(
        {
            "otp_required": True,
            "email": email,
            "detail": "We sent a 6-digit code to your email.",
        },
        status=http_status,
    )


def find_active_user(email):
    return User.objects.filter(email__iexact=email.strip(), is_active=True).first()


class RegisterView(APIView):
    """Create a patient account, then email an OTP to finish signing in."""

    permission_classes = [AllowAny]
    throttle_scope = "register"

    @extend_schema(request=RegisterSerializer, responses={201: OTPChallengeResponse, 503: DetailResponse})
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        try:
            issue_otp(user, EmailOTP.Purpose.LOGIN)
        except EmailDeliveryError as exc:
            return Response(
                {"detail": f"Account created, but {exc} Try logging in again in a moment."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return otp_challenge_response(user.email, status.HTTP_201_CREATED)


class LoginView(APIView):
    """Step 1 of login: check the password and email an OTP. No tokens are issued here."""

    permission_classes = [AllowAny]
    throttle_scope = "login"

    @extend_schema(
        request=LoginSerializer,
        responses={200: OTPChallengeResponse, 401: DetailResponse, 503: DetailResponse},
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()

        user = authenticate(request, email=email, password=serializer.validated_data["password"])
        if user is None:
            record(request, Action.LOGIN_FAILED, f"Wrong password or unknown email: {email}", actor_email=email)
            return Response(
                {"detail": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED
            )

        try:
            issue_otp(user, EmailOTP.Purpose.LOGIN)
        except EmailDeliveryError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return otp_challenge_response(user.email)


class VerifyOTPView(APIView):
    """Step 2 of login: check the OTP and issue JWT tokens."""

    permission_classes = [AllowAny]
    throttle_scope = "otp"

    @extend_schema(request=VerifyOTPSerializer, responses={200: TokenResponse, 400: DetailResponse})
    def post(self, request):
        serializer = VerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = find_active_user(serializer.validated_data["email"])
        if user is None:
            return Response({"detail": "Invalid OTP."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            verify_otp(user, EmailOTP.Purpose.LOGIN, serializer.validated_data["otp"])
        except OTPError as exc:
            record(request, Action.LOGIN_FAILED, f"Wrong sign-in code: {user.email}", actor=user)
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        user.is_email_verified = True
        user.last_login = timezone.now()
        user.save(update_fields=["is_email_verified", "last_login"])
        record(request, Action.LOGIN, f"Signed in: {user.email}", actor=user)

        return Response({**tokens_for(user), "user": UserSerializer(user).data})


class ForgotPasswordView(APIView):
    """Email a password-reset OTP. Always answers the same way so emails can't be probed."""

    permission_classes = [AllowAny]
    throttle_scope = "password"

    @extend_schema(request=ForgotPasswordSerializer, responses={200: DetailResponse})
    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = find_active_user(serializer.validated_data["email"])
        if user is not None:
            try:
                issue_otp(user, EmailOTP.Purpose.PASSWORD_RESET)
            except EmailDeliveryError:
                logger.exception("Could not send password reset OTP")

        return Response(
            {"detail": "If an account exists for this email, a reset code has been sent."}
        )


class ResetPasswordView(APIView):
    """Set a new password with the emailed reset code. Signs the user out everywhere."""

    permission_classes = [AllowAny]
    throttle_scope = "password"

    @extend_schema(request=ResetPasswordSerializer, responses={200: DetailResponse, 400: DetailResponse})
    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        user = find_active_user(data["email"])
        if user is None:
            return Response({"detail": "Invalid OTP."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            validate_password(data["new_password"], user)
        except DjangoValidationError as exc:
            return Response({"new_password": exc.messages}, status=status.HTTP_400_BAD_REQUEST)

        try:
            verify_otp(user, EmailOTP.Purpose.PASSWORD_RESET, data["otp"])
        except OTPError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(data["new_password"])
        user.save(update_fields=["password"])
        record(request, Action.PASSWORD_RESET, f"Reset password: {user.email}", actor=user)

        # Sign the user out everywhere.
        for token in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=token)

        return Response({"detail": "Password updated. You can now log in."})


class LogoutView(APIView):
    """Revoke a refresh token."""

    permission_classes = [IsAuthenticated]

    @extend_schema(request=LogoutSerializer, responses={204: None, 400: DetailResponse})
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            if str(token.get("user_id")) != str(request.user.pk):
                raise TokenError("Token does not belong to this user")
            token.blacklist()
        except TokenError:
            return Response({"detail": "Invalid token."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    """The signed-in user's own profile."""

    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "options"]

    def get_object(self):
        return self.request.user


class PatientViewSet(viewsets.ModelViewSet):
    """Patients, for admin and reception. Reception can add walk-in patients;
    only admins can delete. ?search= matches name, email or mobile; add ?page=
    for pages."""

    http_method_names = ["get", "post", "patch", "delete", "options"]

    def get_serializer_class(self):
        return PatientCreateSerializer if self.action == "create" else UserSerializer

    def get_queryset(self):
        queryset = User.objects.filter(role=User.Role.PATIENT).order_by("-date_joined", "-id")
        queryset = demo_scoped(queryset, self.request.user, patient_field=None)
        term = self.request.query_params.get("search", "").strip()
        if term:
            words = term.split()
            for word in words:
                queryset = queryset.filter(
                    Q(first_name__icontains=word)
                    | Q(last_name__icontains=word)
                    | Q(email__icontains=word)
                    | Q(phone__icontains=word)
                )
        return queryset

    def perform_create(self, serializer):
        # Patients added from a demo account belong to the demo (removed at its next rebuild).
        patient = serializer.save(is_demo=self.request.user.is_demo)
        record(self.request, Action.PATIENT_CREATED, f"Added patient {patient.full_name or patient.email}", target=patient)

    def get_permissions(self):
        if self.action == "destroy":
            return [IsAdmin()]
        return [IsAdminOrReceptionist()]

    def perform_destroy(self, instance):
        label = f"Deleted patient {instance.full_name or instance.email} ({instance.email})"
        instance.delete()
        record(self.request, Action.PATIENT_DELETED, label)

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            # Bills are financial records and must be kept.
            return Response(
                {"detail": "This patient has bills on record, so they cannot be deleted."},
                status=status.HTTP_400_BAD_REQUEST,
            )
