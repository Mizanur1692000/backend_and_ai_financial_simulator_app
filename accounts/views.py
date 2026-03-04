import logging

from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import OTPVerification
from .models import FinancialProfile
from .serializers import (
    FinancialProfileSerializer,
    ForgotPasswordSerializer,
    RegisterSerializer,
    ResendOTPSerializer,
    ResetPasswordSerializer,
    UserProfileSerializer,
    VerifyOTPSerializer,
)
from .utils import send_otp_email
from simulator.services.calculator import calculate_financial_impact
from simulator.services.ai_engine import generate_ai_guidance

logger = logging.getLogger("accounts")
User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """Step 1: Create an inactive account and send a 6-digit OTP to the user's email."""

    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # Remove any previously unverified account with the same email
        email = serializer.validated_data["email"]
        User.objects.filter(email__iexact=email, is_active=False).delete()

        user = serializer.save()
        otp = OTPVerification.generate_for(user)

        try:
            send_otp_email(user.email, otp.code)
        except Exception as e:
            logger.error("OTP email failed for %s: %s", user.email, e)
            otp.delete()
            user.delete()
            return Response(
                {"detail": "Could not send OTP email. Please try again later."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        logger.info("OTP sent to %s", user.email)
        return Response(
            {
                "detail": "Account created. A 6-digit OTP has been sent to your email.",
                "email": user.email,
            },
            status=status.HTTP_201_CREATED,
        )


class VerifyOTPView(generics.GenericAPIView):
    """Step 2: Verify the OTP, activate the account, and return JWT tokens."""

    serializer_class = VerifyOTPSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        otp = serializer.validated_data["otp"]

        user.is_active = True
        user.save(update_fields=["is_active"])
        otp.is_used = True
        otp.save(update_fields=["is_used"])

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "detail": "Account verified successfully.",
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                },
                "tokens": {
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                },
            },
            status=status.HTTP_200_OK,
        )


class ResendOTPView(generics.GenericAPIView):
    """Delete the old OTP, generate a fresh one, and resend it."""

    serializer_class = ResendOTPSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        otp = OTPVerification.generate_for(user)

        try:
            send_otp_email(user.email, otp.code)
        except Exception as e:
            logger.error("OTP resend failed for %s: %s", user.email, e)
            otp.delete()
            return Response(
                {"detail": "Could not send OTP email. Please try again later."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {"detail": "A new OTP has been sent to your email."},
            status=status.HTTP_200_OK,
        )


class MeView(generics.RetrieveUpdateAPIView):
    """Retrieve or update the currently authenticated user's profile."""

    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class FinancialProfileView(generics.RetrieveUpdateAPIView):
    """GET / PUT / PATCH / POST the authenticated user's financial profile.

    The profile is auto-created on first access so the user never gets a 404.
    POST behaves like a full save — all provided fields are written to the DB."""

    serializer_class = FinancialProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        profile, _ = FinancialProfile.objects.get_or_create(user=self.request.user)
        return profile

    def post(self, request, *args, **kwargs):
        """Save financial profile data to the database."""
        profile, _ = FinancialProfile.objects.get_or_create(user=request.user)
        serializer = self.get_serializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {
                "detail": "Financial profile saved successfully.",
                "profile": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(generics.GenericAPIView):
    """Blacklist the refresh token to invalidate the session."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            RefreshToken(refresh_token).blacklist()
        except Exception:
            return Response(
                {"detail": "Invalid or expired token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"detail": "Successfully logged out."}, status=status.HTTP_200_OK)


class ForgotPasswordView(generics.GenericAPIView):
    """Send a password-reset OTP to the user's email."""

    serializer_class = ForgotPasswordSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        user = User.objects.get(email__iexact=email)
        otp = OTPVerification.generate_for(user)

        try:
            send_otp_email(user.email, otp.code, subject="Reset Your Password")
        except Exception as e:
            logger.error("Password reset email failed for %s: %s", user.email, e)
            otp.delete()
            return Response(
                {"detail": "Could not send email. Please try again later."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {"detail": "A password-reset code has been sent to your email."},
            status=status.HTTP_200_OK,
        )


class ResetPasswordView(generics.GenericAPIView):
    """Verify the OTP and set a new password."""

    serializer_class = ResetPasswordSerializer
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = serializer.validated_data["user"]
        otp = serializer.validated_data["otp"]

        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        otp.is_used = True
        otp.save(update_fields=["is_used"])

        return Response(
            {"detail": "Password has been reset successfully. You can now log in."},
            status=status.HTTP_200_OK,
        )


class ProfileSimulationView(APIView):
    """Run an AI financial simulation directly from the user's saved financial profile.

    No request body required — all data is loaded from the profile saved via
    PUT /api/auth/financial-profile/. The profile is NOT modified by this call.
    """

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        profile, _ = FinancialProfile.objects.get_or_create(user=request.user)
        simulation_data = profile.to_simulation_data()

        if all(v in (None, "", 0) for v in simulation_data.values()):
            return Response(
                {"detail": "Your financial profile is empty. Please fill it in first via PUT /api/auth/financial-profile/."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        calculation = calculate_financial_impact(simulation_data)
        if not calculation:
            return Response(
                {"detail": "Unable to perform calculation with the saved profile data."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user
        ai_guidance = generate_ai_guidance(
            simulation_data,
            calculation,
            user_profile={
                "username": user.username,
                "email": user.email,
                "date_joined": user.date_joined.strftime("%Y-%m-%d"),
            },
        )
        ai_guidance_text = ai_guidance.get("guidance") if isinstance(ai_guidance, dict) else str(ai_guidance)

        profile_snapshot = FinancialProfileSerializer(profile).data

        return Response(
            {
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                },
                "profile": profile_snapshot,
                "calculation": calculation,
                "ai_guidance": ai_guidance,
                "ai_guidance_text": ai_guidance_text,
            },
            status=status.HTTP_200_OK,
        )
